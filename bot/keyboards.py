"""Inline keyboard builders for user and admin flows."""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from .database import DepositRecord, OrderRecord
from .locales import t
from .providers import CountryOffer, ServiceInfo
from .settings_service import LiveSettings, RuntimeSettingsService

SERVICES_PER_PAGE = 8
COUNTRIES_PER_PAGE = 8


def main_menu_kb(lang: str, is_admin: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=t(lang, "btn_buy"), callback_data="buy:svc:0")
    )
    builder.row(
        InlineKeyboardButton(text=t(lang, "btn_wallet"), callback_data="wallet"),
        InlineKeyboardButton(text=t(lang, "btn_orders"), callback_data="orders"),
    )
    builder.row(
        InlineKeyboardButton(text=t(lang, "btn_language"), callback_data="lang:menu"),
        InlineKeyboardButton(text=t(lang, "btn_support"), callback_data="support"),
    )
    if is_admin:
        builder.row(
            InlineKeyboardButton(text=t(lang, "btn_admin"), callback_data="adm:home")
        )
    return builder.as_markup()


def back_home_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "btn_back_home"), callback_data="home")]
        ]
    )


def services_kb(
    lang: str, services: list[ServiceInfo], page: int = 0
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    total = len(services)
    start = page * SERVICES_PER_PAGE
    chunk = services[start : start + SERVICES_PER_PAGE]

    buttons = [
        InlineKeyboardButton(
            text=f"{svc.emoji} {svc.name}",
            callback_data=f"buy:srv:{svc.code}:0",
        )
        for svc in chunk
    ]
    for i in range(0, len(buttons), 2):
        builder.row(*buttons[i : i + 2])

    nav: list[InlineKeyboardButton] = []
    if page > 0:
        nav.append(
            InlineKeyboardButton(
                text=t(lang, "btn_prev"), callback_data=f"buy:svc:{page - 1}"
            )
        )
    if start + SERVICES_PER_PAGE < total:
        nav.append(
            InlineKeyboardButton(
                text=t(lang, "btn_next"), callback_data=f"buy:svc:{page + 1}"
            )
        )
    if nav:
        builder.row(*nav)

    builder.row(
        InlineKeyboardButton(text=t(lang, "btn_back_home"), callback_data="home")
    )
    return builder.as_markup()


def countries_kb(
    lang: str,
    service_code: str,
    offers: list[CountryOffer],
    live: LiveSettings,
    settings_svc: RuntimeSettingsService,
    page: int = 0,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    start = page * COUNTRIES_PER_PAGE
    chunk = offers[start : start + COUNTRIES_PER_PAGE]

    for idx_offset, offer in enumerate(chunk):
        global_idx = start + idx_offset
        sell_price = settings_svc.compute_price(live, offer.cost, service_code)
        builder.row(
            InlineKeyboardButton(
                text=(
                    f"{offer.country_name} — {sell_price:.3f}{live.currency_symbol} "
                    f"({offer.count})"
                ),
                callback_data=f"buy:cnf:{service_code}:{global_idx}",
            )
        )

    nav: list[InlineKeyboardButton] = []
    if page > 0:
        nav.append(
            InlineKeyboardButton(
                text=t(lang, "btn_prev"),
                callback_data=f"buy:srv:{service_code}:{page - 1}",
            )
        )
    if start + COUNTRIES_PER_PAGE < len(offers):
        nav.append(
            InlineKeyboardButton(
                text=t(lang, "btn_next"),
                callback_data=f"buy:srv:{service_code}:{page + 1}",
            )
        )
    if nav:
        builder.row(*nav)

    builder.row(
        InlineKeyboardButton(text=t(lang, "btn_back"), callback_data="buy:svc:0"),
        InlineKeyboardButton(text=t(lang, "btn_back_home"), callback_data="home"),
    )
    return builder.as_markup()


def confirm_buy_kb(
    lang: str, service_code: str, offer_idx: int
) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_confirm_buy"),
                    callback_data=f"buy:go:{service_code}:{offer_idx}",
                )
            ],
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_back"),
                    callback_data=f"buy:srv:{service_code}:0",
                ),
                InlineKeyboardButton(
                    text=t(lang, "btn_back_home"), callback_data="home"
                ),
            ],
        ]
    )


def active_order_kb(lang: str, order_id: int, is_pending: bool) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    if is_pending:
        rows.append(
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_check_sms"),
                    callback_data=f"ord:chk:{order_id}",
                )
            ]
        )
        rows.append(
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_cancel_order"),
                    callback_data=f"ord:cxl:{order_id}",
                )
            ]
        )
    rows.append(
        [
            InlineKeyboardButton(text=t(lang, "btn_orders"), callback_data="orders"),
            InlineKeyboardButton(text=t(lang, "btn_back_home"), callback_data="home"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def wallet_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_deposit"), callback_data="deposit:info"
                )
            ],
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_back_home"), callback_data="home"
                )
            ],
        ]
    )


def deposit_info_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_submit_deposit"), callback_data="deposit:new"
                )
            ],
            [
                InlineKeyboardButton(text=t(lang, "btn_back"), callback_data="wallet"),
                InlineKeyboardButton(
                    text=t(lang, "btn_back_home"), callback_data="home"
                ),
            ],
        ]
    )


def orders_list_kb(lang: str, orders: list[OrderRecord]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    icon_map = {
        "pending": "⏳",
        "received": "✅",
        "cancelled": "♻️",
        "expired": "⌛",
    }
    for ord_rec in orders:
        icon = icon_map.get(ord_rec.status, "📱")
        builder.row(
            InlineKeyboardButton(
                text=f"{icon} #{ord_rec.id} • {ord_rec.service_name} • {ord_rec.phone_number}",
                callback_data=f"ord:view:{ord_rec.id}",
            )
        )
    builder.row(
        InlineKeyboardButton(text=t(lang, "btn_back_home"), callback_data="home")
    )
    return builder.as_markup()


def language_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇲🇦 العربية", callback_data="lang:set:ar"),
                InlineKeyboardButton(text="🇺🇸 English", callback_data="lang:set:en"),
                InlineKeyboardButton(text="🇫🇷 Français", callback_data="lang:set:fr"),
            ],
            [
                InlineKeyboardButton(
                    text=t(lang, "btn_back_home"), callback_data="home"
                )
            ],
        ]
    )


def support_kb(lang: str, support_username: str) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    if support_username:
        rows.append(
            [
                InlineKeyboardButton(
                    text="💬 Telegram Support",
                    url=f"https://t.me/{support_username}",
                )
            ]
        )
    rows.append(
        [InlineKeyboardButton(text=t(lang, "btn_back_home"), callback_data="home")]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_menu_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📊 Statistics", callback_data="adm:stats"),
                InlineKeyboardButton(text="🌐 Provider Balance", callback_data="adm:prov"),
            ],
            [
                InlineKeyboardButton(text="💳 Add/Edit Balance", callback_data="adm:bal"),
                InlineKeyboardButton(text="📥 Pending Deposits", callback_data="adm:deps"),
            ],
            [
                InlineKeyboardButton(text="📢 Broadcast", callback_data="adm:bc"),
            ],
            [
                InlineKeyboardButton(text=t(lang, "btn_back_home"), callback_data="home"),
            ],
        ]
    )


def admin_deposit_action_kb(deposit_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Approve & Credit", callback_data=f"adm:dep:ok:{deposit_id}"
                ),
                InlineKeyboardButton(
                    text="❌ Reject", callback_data=f"adm:dep:no:{deposit_id}"
                ),
            ]
        ]
    )


def admin_pending_deposits_kb(
    lang: str, deposits: list[DepositRecord]
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for dep in deposits:
        builder.row(
            InlineKeyboardButton(
                text=f"✅ #{dep.id} (User {dep.user_id}: +{dep.amount:.2f})",
                callback_data=f"adm:dep:ok:{dep.id}",
            ),
            InlineKeyboardButton(
                text=f"❌ #{dep.id}",
                callback_data=f"adm:dep:no:{dep.id}",
            ),
        )
    builder.row(
        InlineKeyboardButton(text="🔙 Admin Panel", callback_data="adm:home"),
        InlineKeyboardButton(text=t(lang, "btn_back_home"), callback_data="home"),
    )
    return builder.as_markup()
