"""Admin panel handlers (stats, balance adjustment, deposit approval, broadcast)."""

from __future__ import annotations

import asyncio
import html
import logging
from aiogram import Bot, F, Router
from aiogram.filters import BaseFilter, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from ..database import Database
from ..keyboards import admin_menu_kb, admin_pending_deposits_kb
from ..locales import t
from ..providers import ProviderError, SMSProvider
from ..settings_service import RuntimeSettingsService
from .user import safe_edit

logger = logging.getLogger(__name__)


class AdminStates(StatesGroup):
    waiting_balance_input = State()
    waiting_broadcast = State()


class IsLiveAdminFilter(BaseFilter):
    def __init__(self, settings_svc: RuntimeSettingsService) -> None:
        self.settings_svc = settings_svc

    async def __call__(self, event: Message | CallbackQuery) -> bool:
        user = event.from_user
        if not user:
            return False
        live = await self.settings_svc.get_live()
        return user.id in live.admin_ids


def build_admin_router(
    db: Database, provider: SMSProvider, settings_svc: RuntimeSettingsService
) -> Router:
    router = Router(name="admin")
    admin_filter = IsLiveAdminFilter(settings_svc)
    router.message.filter(admin_filter)
    router.callback_query.filter(admin_filter)

    async def _user_lang(user_id: int) -> str:
        live = await settings_svc.get_live()
        user = await db.get_user(user_id)
        return user.lang if user else live.default_lang

    @router.message(Command("admin"))
    async def cmd_admin(message: Message, state: FSMContext) -> None:
        await state.clear()
        if not message.from_user:
            return
        lang = await _user_lang(message.from_user.id)
        await message.answer(
            "⚙️ <b>Admin Control Panel</b>",
            reply_markup=admin_menu_kb(lang),
        )

    @router.callback_query(F.data == "adm:home")
    async def cb_admin_home(callback: CallbackQuery, state: FSMContext) -> None:
        await state.clear()
        lang = await _user_lang(callback.from_user.id)
        await safe_edit(
            callback, "⚙️ <b>Admin Control Panel</b>", admin_menu_kb(lang)
        )
        await callback.answer()

    @router.callback_query(F.data == "adm:stats")
    async def cb_admin_stats(callback: CallbackQuery) -> None:
        live = await settings_svc.get_live()
        lang = await _user_lang(callback.from_user.id)
        stats = await db.get_stats()
        cur = html.escape(live.currency_symbol)
        text = (
            "📊 <b>Bot Statistics</b>\n\n"
            f"👥 Total Users: <code>{stats['users']}</code>\n"
            f"💰 Total User Balances: <code>{stats['total_user_balances']:.3f}{cur}</code>\n"
            f"📱 Total Orders: <code>{stats['total_orders']}</code>\n"
            f"✅ Completed SMS: <code>{stats['completed_orders']}</code>\n"
            f"💵 Total Revenue: <code>{stats['revenue']:.3f}{cur}</code>\n"
            f"📥 Pending Deposits: <code>{stats['pending_deposits']}</code>"
        )
        await safe_edit(callback, text, admin_menu_kb(lang))
        await callback.answer()

    @router.callback_query(F.data == "adm:prov")
    async def cb_admin_provider(callback: CallbackQuery) -> None:
        live = await settings_svc.get_live()
        lang = await _user_lang(callback.from_user.id)
        try:
            bal = await provider.get_balance()
            bal_text = f"<code>{bal:.3f}</code>"
        except ProviderError as exc:
            bal_text = f"Error: <code>{html.escape(str(exc))}</code>"

        text = (
            "🌐 <b>SMS Provider Status</b>\n\n"
            f"🔌 Active Provider: <code>{html.escape(provider.name)}</code>\n"
            f"📈 Price Markup: <code>+{live.price_markup_percent:.0f}%</code>\n"
            f"🏦 Provider Balance: {bal_text}"
        )
        await safe_edit(callback, text, admin_menu_kb(lang))
        await callback.answer()

    @router.callback_query(F.data == "adm:bal")
    async def cb_admin_balance_prompt(
        callback: CallbackQuery, state: FSMContext
    ) -> None:
        await state.set_state(AdminStates.waiting_balance_input)
        if callback.message:
            await callback.message.answer(
                "💳 Send <code>USER_ID AMOUNT</code> or <code>@username AMOUNT</code>\n"
                "Examples:\n"
                "• <code>123456789 10</code> (adds 10)\n"
                "• <code>123456789 -5</code> (deducts 5)\n\n"
                "Send /cancel to abort."
            )
        await callback.answer()

    @router.message(AdminStates.waiting_balance_input)
    async def msg_admin_balance(message: Message, state: FSMContext, bot: Bot) -> None:
        if not message.from_user:
            return
        live = await settings_svc.get_live()
        lang = await _user_lang(message.from_user.id)
        parts = (message.text or "").strip().split()
        if len(parts) != 2:
            await message.answer(
                "❌ Format: <code>USER_ID AMOUNT</code> (e.g. <code>123456789 10</code>)"
            )
            return

        target_raw, amount_raw = parts
        try:
            delta = round(float(amount_raw.replace(",", ".")), 3)
        except ValueError:
            await message.answer("❌ Invalid amount.")
            return

        target_user = (
            await db.get_user(int(target_raw))
            if target_raw.lstrip("-").isdigit()
            else await db.get_user_by_username(target_raw)
        )

        if not target_user:
            await message.answer(
                "❌ User not found. Ask the user to send /start to the bot first."
            )
            return

        new_bal = await db.adjust_balance(target_user.user_id, delta)
        await state.clear()
        cur = html.escape(live.currency_symbol)
        await message.answer(
            f"✅ Updated balance for <code>{target_user.user_id}</code>.\n"
            f"New balance: <code>{new_bal:.3f}{cur}</code>",
            reply_markup=admin_menu_kb(lang),
        )
        if delta > 0:
            try:
                await bot.send_message(
                    chat_id=target_user.user_id,
                    text=(
                        f"💰 <b>+{delta:.3f}{cur}</b> has been added to your balance!\n"
                        f"New balance: <code>{new_bal:.3f}{cur}</code>"
                    ),
                )
            except Exception:
                pass

    @router.callback_query(F.data == "adm:deps")
    async def cb_admin_pending_deposits(callback: CallbackQuery) -> None:
        live = await settings_svc.get_live()
        lang = await _user_lang(callback.from_user.id)
        deposits = await db.get_pending_deposits(limit=10)
        if not deposits:
            await safe_edit(
                callback,
                "✅ No pending deposit requests.",
                admin_menu_kb(lang),
            )
            await callback.answer()
            return

        lines = ["📥 <b>Pending Deposit Requests:</b>\n"]
        cur = html.escape(live.currency_symbol)
        for dep in deposits:
            lines.append(
                f"• <b>#{dep.id}</b> — User <code>{dep.user_id}</code> — "
                f"<code>{dep.amount:.3f}{cur}</code> ({html.escape(dep.proof_text[:40])})"
            )
        await safe_edit(
            callback,
            "\n".join(lines),
            admin_pending_deposits_kb(lang, deposits),
        )
        await callback.answer()

    @router.callback_query(F.data.startswith("adm:dep:"))
    async def cb_admin_resolve_deposit(callback: CallbackQuery, bot: Bot) -> None:
        live = await settings_svc.get_live()
        _, _, action, dep_id_str = callback.data.split(":")
        dep_id = int(dep_id_str)
        approve = action == "ok"
        dep = await db.resolve_deposit(dep_id, approve=approve)
        if not dep:
            await callback.answer(
                "Deposit already processed or not found.", show_alert=True
            )
            return

        target_user = await db.get_user(dep.user_id)
        user_lang = target_user.lang if target_user else live.default_lang
        new_bal = target_user.balance if target_user else 0.0
        cur = html.escape(live.currency_symbol)

        status_label = "✅ APPROVED" if approve else "❌ REJECTED"
        if callback.message:
            if callback.message.photo:
                await callback.message.edit_caption(
                    caption=f"{callback.message.caption or ''}\n\n<b>{status_label}</b>"
                )
            else:
                await callback.message.edit_text(
                    text=f"{callback.message.text or ''}\n\n<b>{status_label}</b>"
                )

        try:
            if approve:
                await bot.send_message(
                    chat_id=dep.user_id,
                    text=t(
                        user_lang,
                        "deposit_approved_user",
                        deposit_id=dep.id,
                        amount=dep.amount,
                        balance=new_bal,
                        currency=cur,
                    ),
                )
            else:
                await bot.send_message(
                    chat_id=dep.user_id,
                    text=t(user_lang, "deposit_rejected_user", deposit_id=dep.id),
                )
        except Exception as exc:
            logger.warning("Could not notify user %s: %s", dep.user_id, exc)

        await callback.answer(status_label)

    @router.callback_query(F.data == "adm:bc")
    async def cb_admin_broadcast_prompt(
        callback: CallbackQuery, state: FSMContext
    ) -> None:
        await state.set_state(AdminStates.waiting_broadcast)
        if callback.message:
            await callback.message.answer(
                "📢 Send the message you want to broadcast to all users.\n"
                "Send /cancel to abort."
            )
        await callback.answer()

    @router.message(AdminStates.waiting_broadcast)
    async def msg_admin_broadcast(
        message: Message, state: FSMContext, bot: Bot
    ) -> None:
        if not message.from_user:
            return
        lang = await _user_lang(message.from_user.id)
        text = message.html_text or message.text or ""
        if not text:
            await message.answer("❌ Empty message.")
            return

        await state.clear()
        user_ids = await db.get_all_user_ids()
        sent = 0
        failed = 0
        for uid in user_ids:
            try:
                await bot.send_message(chat_id=uid, text=text)
                sent += 1
            except Exception:
                failed += 1
            await asyncio.sleep(0.05)

        await message.answer(
            f"📢 Broadcast complete!\n✅ Sent: {sent}\n❌ Failed: {failed}",
            reply_markup=admin_menu_kb(lang),
        )

    return router
