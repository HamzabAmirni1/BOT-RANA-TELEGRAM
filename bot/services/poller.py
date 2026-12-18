"""Background OTP polling and offer cache helpers."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Optional

from aiogram import Bot

from ..config import Config
from ..database import Database
from ..keyboards import active_order_kb
from ..locales import t
from ..providers import CountryOffer, ProviderError, SMSProvider, ServiceInfo
from ..settings_service import RuntimeSettingsService

logger = logging.getLogger(__name__)


class OfferCache:
    """Short-lived in-memory cache of country offers per service."""

    def __init__(self, ttl_sec: float = 60.0) -> None:
        self.ttl_sec = ttl_sec
        self._store: dict[str, tuple[float, list[CountryOffer]]] = {}

    def clear(self) -> None:
        self._store.clear()

    async def get_offers(
        self, provider: SMSProvider, service: ServiceInfo, force: bool = False
    ) -> list[CountryOffer]:
        now = time.monotonic()
        cached = self._store.get(service.code)
        if not force and cached and (now - cached[0]) < self.ttl_sec:
            return cached[1]
        offers = await provider.get_countries_for_service(service)
        self._store[service.code] = (now, offers)
        return offers

    def get_offer_by_index(
        self, service_code: str, index: int
    ) -> Optional[CountryOffer]:
        cached = self._store.get(service_code)
        if not cached:
            return None
        offers = cached[1]
        if 0 <= index < len(offers):
            return offers[index]
        return None


class OTPPoller:
    """Manages background asyncio tasks that watch active orders for incoming SMS."""

    def __init__(
        self,
        db: Database,
        provider: SMSProvider,
        config: Config,
        settings_svc: RuntimeSettingsService,
    ) -> None:
        self.db = db
        self.provider = provider
        self.config = config
        self.settings_svc = settings_svc
        self._tasks: dict[int, asyncio.Task[None]] = {}

    def start_polling(self, bot: Bot, order_id: int) -> None:
        existing = self._tasks.get(order_id)
        if existing and not existing.done():
            return
        task = asyncio.create_task(self._poll_loop(bot, order_id))
        self._tasks[order_id] = task
        task.add_done_callback(lambda _: self._tasks.pop(order_id, None))

    def stop_polling(self, order_id: int) -> None:
        task = self._tasks.pop(order_id, None)
        if task and not task.done():
            task.cancel()

    async def stop_all(self) -> None:
        tasks = list(self._tasks.values())
        self._tasks.clear()
        for task in tasks:
            if not task.done():
                task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _poll_loop(self, bot: Bot, order_id: int) -> None:
        deadline = time.monotonic() + self.config.otp_timeout_sec
        try:
            while time.monotonic() < deadline:
                await asyncio.sleep(self.config.otp_poll_interval_sec)

                order = await self.db.get_order(order_id)
                if not order or order.status != "pending":
                    return

                live = await self.settings_svc.get_live()
                user = await self.db.get_user(order.user_id)
                lang = user.lang if user else live.default_lang

                try:
                    result = await self.provider.check_sms(order.provider_order_id)
                except ProviderError as exc:
                    logger.warning("Poll error for order #%s: %s", order_id, exc)
                    continue

                if result.status == "received" and result.code:
                    updated = await self.db.mark_order_received(
                        order_id,
                        result.code,
                        result.full_text or result.code,
                    )
                    if updated:
                        await self.provider.finish_number(order.provider_order_id)
                        await bot.send_message(
                            chat_id=order.user_id,
                            text=t(
                                lang,
                                "sms_received",
                                order_id=order.id,
                                phone=order.phone_number,
                                code=result.code,
                                full_text=result.full_text or result.code,
                            ),
                            reply_markup=active_order_kb(lang, order.id, is_pending=False),
                        )
                    return

                if result.status == "cancelled":
                    if await self.db.mark_order_cancelled(order_id, status="cancelled"):
                        await self.db.credit_balance(
                            order.user_id, order.price, is_refund=True
                        )
                        await bot.send_message(
                            chat_id=order.user_id,
                            text=t(
                                lang,
                                "order_cancelled",
                                order_id=order.id,
                                phone=order.phone_number,
                                price=order.price,
                                currency=live.currency_symbol,
                            ),
                        )
                    return

            # Timed out without SMS: auto-cancel and refund
            order = await self.db.get_order(order_id)
            if order and order.status == "pending":
                live = await self.settings_svc.get_live()
                await self.provider.cancel_number(order.provider_order_id)
                if await self.db.mark_order_cancelled(order_id, status="expired"):
                    await self.db.credit_balance(
                        order.user_id, order.price, is_refund=True
                    )
                    user = await self.db.get_user(order.user_id)
                    lang = user.lang if user else live.default_lang
                    await bot.send_message(
                        chat_id=order.user_id,
                        text=t(
                            lang,
                            "order_cancelled",
                            order_id=order.id,
                            phone=order.phone_number,
                            price=order.price,
                            currency=live.currency_symbol,
                        ),
                    )
        except asyncio.CancelledError:
            return
        except Exception:
            logger.exception("Unexpected error in OTP poller for order #%s", order_id)
