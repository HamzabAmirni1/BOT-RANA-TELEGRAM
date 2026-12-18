"""User command, inline button, and FSM handlers using live runtime settings."""

from __future__ import annotations

import html
import logging
from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message

from ..database import Database, OrderRecord, UserRecord
from ..keyboards import (
    active_order_kb,
    admin_deposit_action_kb,
    back_home_kb,
    confirm_buy_kb,
    countries_kb,
    deposit_info_kb,
    language_kb,
    main_menu_kb,
    orders_list_kb,
    services_kb,
    support_kb,
    wallet_kb,
)
from ..locales import SUPPORTED_LANGS, t
from ..providers import ProviderError, SMSProvider
from ..services.poller import OTPPoller, OfferCache
from ..settings_service import LiveSettings, RuntimeSettingsService

logger = logging.getLogger(__name__)


class DepositStates(StatesGroup):
    waiting_amount = State()
    waiting_proof = State()


async def safe_edit(
    callback: CallbackQuery, text: str, reply_markup: InlineKeyboardMarkup
) -> None:
    if not callback.message:
        return
    try:
        await callback.message.edit_text(text=text, reply_markup=reply_markup)
    except TelegramBadRequest as exc:
        if "message is not modified" not in str(exc).lower():
            await callback.message.answer(text=text, reply_markup=reply_markup)


def _format_order_detail(lang: str, order: OrderRecord, currency: str) -> str:
    status_key = f"status_{order.status}"
    return t(
        lang,
        "order_detail",
        order_id=order.id,
        service=html.escape(order.service_name),
        country=html.escape(order.country_name),
        phone=html.escape(order.phone_number),
        price=order.price,
        currency=html.escape(currency),
        status=t(lang, status_key),
        code=html.escape(order.sms_code or "-"),
    )


def build_user_router(
    db: Database,
    provider: SMSProvider,
    settings_svc: RuntimeSettingsService,
    offer_cache: OfferCache,
    poller: OTPPoller,
) -> Router:
    router = Router(name="user")

    async def ensure_user(tg_user, live: LiveSettings) -> UserRecord:
        return await db.upsert_user(
            user_id=tg_user.id,
            username=tg_user.username or "",
            full_name=tg_user.full_name or str(tg_user.id),
            default_lang=live.default_lang,
        )

    async def check_access(
        tg_user, live: LiveSettings, reply_target: Message | CallbackQuery
    ) -> Optional[UserRecord]:
        user = await ensure_user(tg_user, live)
        is_admin = user.user_id in live.admin_ids
        if user.is_banned and not is_admin:
            msg_text = t(
                user.lang,
                "user_banned",
                support=html.escape(live.support_username),
            )
            if isinstance(reply_target, CallbackQuery):
                await reply_target.answer("Account restricted", show_alert=True)
            else:
                await reply_target.answer(msg_text)
            return None

        if not live.bot_enabled and not is_admin:
            msg_text = t(
                user.lang,
                "bot_maintenance",
                store_name=html.escape(live.store_name),
            )
            if isinstance(reply_target, CallbackQuery):
                await safe_edit(reply_target, msg_text, back_home_kb(user.lang))
                await reply_target.answer()
            else:
                await reply_target.answer(msg_text)
            return None

        return user

    def home_payload(
        user: UserRecord, live: LiveSettings
    ) -> tuple[str, InlineKeyboardMarkup]:
        is_admin = user.user_id in live.admin_ids
        if live.welcome_custom.strip():
            try:
                text = live.welcome_custom.format(
                    name=html.escape(user.full_name or "User"),
                    store_name=html.escape(live.store_name),
                    balance=user.balance,
                    currency=html.escape(live.currency_symbol),
                    provider=html.escape(provider.name),
                )
            except Exception:
                text = html.escape(live.welcome_custom)
        else:
            text = t(
                user.lang,
                "welcome",
                name=html.escape(user.full_name or "User"),
                store_name=html.escape(live.store_name),
                balance=user.balance,
                currency=html.escape(live.currency_symbol),
                provider=html.escape(provider.name),
            )
        return text, main_menu_kb(user.lang, is_admin=is_admin)

    @router.message(CommandStart())
    async def cmd_start(message: Message, state: FSMContext) -> None:
        await state.clear()
        if not message.from_user:
            return
        live = await settings_svc.get_live()
        user = await check_access(message.from_user, live, message)
        if not user:
            return
        text, kb = home_payload(user, live)
        await message.answer(text, reply_markup=kb)

    @router.callback_query(F.data == "home")
    async def cb_home(callback: CallbackQuery, state: FSMContext) -> None:
        await state.clear()
        live = await settings_svc.get_live()
        user = await check_access(callback.from_user, live, callback)
        if not user:
            return
        text, kb = home_payload(user, live)
        await safe_edit(callback, text, kb)
        await callback.answer()

    # ---------- Buy Flow ----------

    @router.callback_query(F.data.startswith("buy:svc:"))
    async def cb_services(callback: CallbackQuery) -> None:
        live = await settings_svc.get_live()
        user = await check_access(callback.from_user, live, callback)
        if not user:
            return
        page = int(callback.data.split(":")[2])
        services = settings_svc.get_active_services(live)
        await safe_edit(
            callback,
            t(
                user.lang,
                "choose_service",
                store_name=html.escape(live.store_name),
            ),
            services_kb(user.lang, services, page=page),
        )
        await callback.answer()

    @router.callback_query(F.data.startswith("buy:srv:"))
    async def cb_countries(callback: CallbackQuery) -> None:
        live = await settings_svc.get_live()
        user = await check_access(callback.from_user, live, callback)
        if not user:
            return
        _, _, service_code, page_str = callback.data.split(":")
        page = int(page_str)
        service = settings_svc.find_service(live, service_code)
        if not service:
            await callback.answer("Service not found", show_alert=True)
            return

        try:
            offers = await offer_cache.get_offers(provider, service)
        except ProviderError as exc:
            await callback.answer(str(exc)[:180], show_alert=True)
            return

        if not offers:
            await safe_edit(
                callback,
                t(user.lang, "no_countries"),
                back_home_kb(user.lang),
            )
            await callback.answer()
            return

        await safe_edit(
            callback,
            t(user.lang, "choose_country", service=f"{service.emoji} {service.name}"),
            countries_kb(
                user.lang, service_code, offers, live, settings_svc, page=page
            ),
        )
        await callback.answer()

    @router.callback_query(F.data.startswith("buy:cnf:"))
    async def cb_confirm_buy(callback: CallbackQuery) -> None:
        live = await settings_svc.get_live()
        user = await check_access(callback.from_user, live, callback)
        if not user:
            return
        _, _, service_code, idx_str = callback.data.split(":")
        offer_idx = int(idx_str)
        service = settings_svc.find_service(live, service_code)
        if not service:
            await callback.answer("Service not found", show_alert=True)
            return

        offer = offer_cache.get_offer_by_index(service_code, offer_idx)
        if not offer:
            offers = await offer_cache.get_offers(provider, service, force=True)
            if 0 <= offer_idx < len(offers):
                offer = offers[offer_idx]
        if not offer:
            await callback.answer("Offer expired, please select again.", show_alert=True)
            return

        sell_price = settings_svc.compute_price(live, offer.cost, service_code)
        await safe_edit(
            callback,
            t(
                user.lang,
                "confirm_buy",
                service=html.escape(service.name),
                country=html.escape(offer.country_name),
                price=sell_price,
                currency=html.escape(live.currency_symbol),
                instructions=html.escape(live.confirm_instructions),
            ),
            confirm_buy_kb(user.lang, service_code, offer_idx),
        )
        await callback.answer()

    @router.callback_query(F.data.startswith("buy:go:"))
    async def cb_execute_buy(callback: CallbackQuery, bot: Bot) -> None:
        live = await settings_svc.get_live()
        user = await check_access(callback.from_user, live, callback)
        if not user:
            return
        _, _, service_code, idx_str = callback.data.split(":")
        offer_idx = int(idx_str)
        service = settings_svc.find_service(live, service_code)
        if not service:
            await callback.answer("Service not found", show_alert=True)
            return

        offer = offer_cache.get_offer_by_index(service_code, offer_idx)
        if not offer:
            await callback.answer("Offer expired, please refresh.", show_alert=True)
            return

        sell_price = settings_svc.compute_price(live, offer.cost, service_code)
        deducted = await db.deduct_balance(user.user_id, sell_price)
        if not deducted:
            fresh = await db.get_user(user.user_id)
            bal = fresh.balance if fresh else user.balance
            await safe_edit(
                callback,
                t(
                    user.lang,
                    "insufficient_balance",
                    price=sell_price,
                    currency=html.escape(live.currency_symbol),
                    balance=bal,
                ),
                wallet_kb(user.lang),
            )
            await callback.answer()
            return

        try:
            activation = await provider.buy_number(service, offer.country_code)
        except ProviderError as exc:
            await db.credit_balance(user.user_id, sell_price, is_refund=True)
            await safe_edit(
                callback,
                t(
                    user.lang,
                    "purchase_failed",
                    reason=html.escape(str(exc)),
                ),
                back_home_kb(user.lang),
            )
            await callback.answer()
            return

        order = await db.create_order(
            user_id=user.user_id,
            provider=provider.name,
            provider_order_id=activation.order_id,
            service_code=service.code,
            service_name=service.name,
            country_code=offer.country_code,
            country_name=offer.country_name,
            phone_number=activation.phone_number,
            price=sell_price,
        )

        poller.start_polling(bot, order.id)

        await safe_edit(
            callback,
            t(
                user.lang,
                "number_purchased",
                store_name=html.escape(live.store_name),
                service=f"{service.emoji} {html.escape(service.name)}",
                country=html.escape(offer.country_name),
                phone=html.escape(order.phone_number),
                price=sell_price,
                currency=html.escape(live.currency_symbol),
                order_id=order.id,
            ),
            active_order_kb(user.lang, order.id, is_pending=True),
        )
        await callback.answer()

    # ---------- Order Check / Cancel / History ----------

    @router.callback_query(F.data.startswith("ord:chk:"))
    async def cb_check_sms(callback: CallbackQuery) -> None:
        live = await settings_svc.get_live()
        user = await ensure_user(callback.from_user, live)
        order_id = int(callback.data.split(":")[2])
        order = await db.get_order(order_id)
        if not order or order.user_id != user.user_id:
            await callback.answer("Order not found", show_alert=True)
            return

        if order.status == "received" and order.sms_code:
            await safe_edit(
                callback,
                t(
                    user.lang,
                    "sms_received",
                    order_id=order.id,
                    phone=html.escape(order.phone_number),
                    code=html.escape(order.sms_code),
                    full_text=html.escape(order.sms_text or order.sms_code),
                ),
                active_order_kb(user.lang, order.id, is_pending=False),
            )
            await callback.answer()
            return

        if order.status != "pending":
            await safe_edit(
                callback,
                _format_order_detail(user.lang, order, live.currency_symbol),
                active_order_kb(user.lang, order.id, is_pending=False),
            )
            await callback.answer()
            return

        try:
            result = await provider.check_sms(order.provider_order_id)
        except ProviderError as exc:
            await callback.answer(str(exc)[:180], show_alert=True)
            return

        if result.status == "received" and result.code:
            poller.stop_polling(order.id)
            if await db.mark_order_received(
                order.id, result.code, result.full_text or result.code
            ):
                await provider.finish_number(order.provider_order_id)
            await safe_edit(
                callback,
                t(
                    user.lang,
                    "sms_received",
                    order_id=order.id,
                    phone=html.escape(order.phone_number),
                    code=html.escape(result.code),
                    full_text=html.escape(result.full_text or result.code),
                ),
                active_order_kb(user.lang, order.id, is_pending=False),
            )
            await callback.answer()
            return

        await callback.answer(
            t(user.lang, "sms_waiting", phone=order.phone_number),
            show_alert=True,
        )

    @router.callback_query(F.data.startswith("ord:cxl:"))
    async def cb_cancel_order(callback: CallbackQuery) -> None:
        live = await settings_svc.get_live()
        user = await ensure_user(callback.from_user, live)
        order_id = int(callback.data.split(":")[2])
        order = await db.get_order(order_id)
        if not order or order.user_id != user.user_id:
            await callback.answer("Order not found", show_alert=True)
            return

        if order.status != "pending":
            await callback.answer(t(user.lang, "cannot_cancel"), show_alert=True)
            return

        try:
            check = await provider.check_sms(order.provider_order_id)
            if check.status == "received" and check.code:
                poller.stop_polling(order.id)
                await db.mark_order_received(
                    order.id, check.code, check.full_text or check.code
                )
                await safe_edit(
                    callback,
                    t(
                        user.lang,
                        "sms_received",
                        order_id=order.id,
                        phone=html.escape(order.phone_number),
                        code=html.escape(check.code),
                        full_text=html.escape(check.full_text or check.code),
                    ),
                    active_order_kb(user.lang, order.id, is_pending=False),
                )
                await callback.answer()
                return
        except ProviderError:
            pass

        poller.stop_polling(order.id)
        await provider.cancel_number(order.provider_order_id)
        cancelled = await db.mark_order_cancelled(order.id, status="cancelled")
        if not cancelled:
            await callback.answer(t(user.lang, "cannot_cancel"), show_alert=True)
            return

        await db.credit_balance(user.user_id, order.price, is_refund=True)
        await safe_edit(
            callback,
            t(
                user.lang,
                "order_cancelled",
                order_id=order.id,
                phone=html.escape(order.phone_number),
                price=order.price,
                currency=html.escape(live.currency_symbol),
            ),
            active_order_kb(user.lang, order.id, is_pending=False),
        )
        await callback.answer()

    @router.callback_query(F.data == "orders")
    async def cb_orders(callback: CallbackQuery) -> None:
        live = await settings_svc.get_live()
        user = await check_access(callback.from_user, live, callback)
        if not user:
            return
        orders = await db.get_user_orders(user.user_id, limit=10)
        if not orders:
            await safe_edit(
                callback,
                t(user.lang, "orders_empty"),
                back_home_kb(user.lang),
            )
            await callback.answer()
            return
        await safe_edit(
            callback,
            t(user.lang, "orders_list"),
            orders_list_kb(user.lang, orders),
        )
        await callback.answer()

    @router.callback_query(F.data.startswith("ord:view:"))
    async def cb_order_view(callback: CallbackQuery) -> None:
        live = await settings_svc.get_live()
        user = await ensure_user(callback.from_user, live)
        order_id = int(callback.data.split(":")[2])
        order = await db.get_order(order_id)
        if not order or order.user_id != user.user_id:
            await callback.answer("Order not found", show_alert=True)
            return

        await safe_edit(
            callback,
            _format_order_detail(user.lang, order, live.currency_symbol),
            active_order_kb(
                user.lang, order.id, is_pending=(order.status == "pending")
            ),
        )
        await callback.answer()

    # ---------- Wallet & Deposit Flow ----------

    @router.callback_query(F.data == "wallet")
    async def cb_wallet(callback: CallbackQuery) -> None:
        live = await settings_svc.get_live()
        user = await check_access(callback.from_user, live, callback)
        if not user:
            return
        count = await db.count_user_orders(user.user_id)
        await safe_edit(
            callback,
            t(
                user.lang,
                "wallet_info",
                store_name=html.escape(live.store_name),
                user_id=user.user_id,
                balance=user.balance,
                total_spent=user.total_spent,
                orders_count=count,
                currency=html.escape(live.currency_symbol),
            ),
            wallet_kb(user.lang),
        )
        await callback.answer()

    @router.callback_query(F.data == "deposit:info")
    async def cb_deposit_info(callback: CallbackQuery) -> None:
        live = await settings_svc.get_live()
        user = await check_access(callback.from_user, live, callback)
        if not user:
            return
        await safe_edit(
            callback,
            t(
                user.lang,
                "deposit_instructions",
                store_name=html.escape(live.store_name),
                payment_info=html.escape(live.payment_info),
                user_id=user.user_id,
            ),
            deposit_info_kb(user.lang),
        )
        await callback.answer()

    @router.callback_query(F.data == "deposit:new")
    async def cb_deposit_new(callback: CallbackQuery, state: FSMContext) -> None:
        live = await settings_svc.get_live()
        user = await check_access(callback.from_user, live, callback)
        if not user:
            return
        await state.set_state(DepositStates.waiting_amount)
        if callback.message:
            await callback.message.answer(t(user.lang, "ask_deposit_amount"))
        await callback.answer()

    @router.message(DepositStates.waiting_amount)
    async def msg_deposit_amount(message: Message, state: FSMContext) -> None:
        if not message.from_user:
            return
        live = await settings_svc.get_live()
        user = await ensure_user(message.from_user, live)
        raw = (message.text or "").strip().replace(",", ".")
        try:
            amount = round(float(raw), 3)
        except ValueError:
            amount = -1.0

        if amount <= 0 or amount > 100000:
            await message.answer(t(user.lang, "invalid_amount"))
            return

        await state.update_data(amount=amount)
        await state.set_state(DepositStates.waiting_proof)
        await message.answer(t(user.lang, "ask_deposit_proof"))

    @router.message(DepositStates.waiting_proof)
    async def msg_deposit_proof(
        message: Message, state: FSMContext, bot: Bot
    ) -> None:
        if not message.from_user:
            return
        live = await settings_svc.get_live()
        user = await ensure_user(message.from_user, live)
        data = await state.get_data()
        amount = float(data.get("amount", 0.0))

        proof_file_id = message.photo[-1].file_id if message.photo else None
        proof_text = (message.caption or message.text or "").strip()
        if not proof_file_id and not proof_text:
            await message.answer(t(user.lang, "ask_deposit_proof"))
            return

        deposit = await db.create_deposit(
            user_id=user.user_id,
            amount=amount,
            proof_text=proof_text,
            proof_file_id=proof_file_id,
        )
        await state.clear()

        await message.answer(
            t(
                user.lang,
                "deposit_submitted",
                deposit_id=deposit.id,
                amount=amount,
                currency=html.escape(live.currency_symbol),
            ),
            reply_markup=back_home_kb(user.lang),
        )

        uname = f"@{user.username}" if user.username else str(user.user_id)
        admin_caption = (
            f"💳 <b>New Deposit Request #{deposit.id}</b>\n\n"
            f"👤 User: {html.escape(user.full_name)} ({html.escape(uname)})\n"
            f"🆔 ID: <code>{user.user_id}</code>\n"
            f"💵 Amount: <code>{amount:.3f}{html.escape(live.currency_symbol)}</code>\n"
            f"📝 Proof: {html.escape(proof_text or '[Photo Attached]')}"
        )
        for admin_id in live.admin_ids:
            try:
                if proof_file_id:
                    await bot.send_photo(
                        chat_id=admin_id,
                        photo=proof_file_id,
                        caption=admin_caption,
                        reply_markup=admin_deposit_action_kb(deposit.id),
                    )
                else:
                    await bot.send_message(
                        chat_id=admin_id,
                        text=admin_caption,
                        reply_markup=admin_deposit_action_kb(deposit.id),
                    )
            except Exception as exc:
                logger.warning("Failed to notify admin %s: %s", admin_id, exc)

    # ---------- Language & Support ----------

    @router.callback_query(F.data == "lang:menu")
    async def cb_lang_menu(callback: CallbackQuery) -> None:
        live = await settings_svc.get_live()
        user = await ensure_user(callback.from_user, live)
        await safe_edit(
            callback,
            t(user.lang, "choose_language"),
            language_kb(user.lang),
        )
        await callback.answer()

    @router.callback_query(F.data.startswith("lang:set:"))
    async def cb_lang_set(callback: CallbackQuery) -> None:
        live = await settings_svc.get_live()
        user = await ensure_user(callback.from_user, live)
        new_lang = callback.data.split(":")[2]
        if new_lang not in SUPPORTED_LANGS:
            await callback.answer("Unsupported language", show_alert=True)
            return
        await db.set_user_lang(user.user_id, new_lang)
        user.lang = new_lang
        await callback.answer(t(new_lang, "language_updated"))
        text, kb = home_payload(user, live)
        await safe_edit(callback, text, kb)

    @router.callback_query(F.data == "support")
    async def cb_support(callback: CallbackQuery) -> None:
        live = await settings_svc.get_live()
        user = await ensure_user(callback.from_user, live)
        await safe_edit(
            callback,
            t(
                user.lang,
                "support_text",
                store_name=html.escape(live.store_name),
                support=html.escape(live.support_username),
            ),
            support_kb(user.lang, live.support_username),
        )
        await callback.answer()

    return router
