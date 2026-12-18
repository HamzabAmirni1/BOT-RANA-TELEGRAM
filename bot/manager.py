"""Lifecycle manager allowing live restarts of the Telegram bot and SMS provider."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from typing import Optional

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message

from .config import Config
from .database import Database
from .handlers.admin import build_admin_router
from .handlers.user import build_user_router
from .keyboards import main_menu_kb
from .locales import t
from .providers import SMSProvider, create_provider
from .services.poller import OTPPoller, OfferCache
from .settings_service import RuntimeSettingsService

logger = logging.getLogger(__name__)


class BotManager:
    """Controls starting, stopping, and live-reloading the Telegram bot."""

    def __init__(
        self,
        config: Config,
        db: Database,
        settings_svc: RuntimeSettingsService,
    ) -> None:
        self.config = config
        self.db = db
        self.settings_svc = settings_svc
        self.offer_cache = OfferCache(ttl_sec=60.0)

        self.bot: Optional[Bot] = None
        self.provider: Optional[SMSProvider] = None
        self.poller: Optional[OTPPoller] = None
        self._dp: Optional[Dispatcher] = None
        self._task: Optional[asyncio.Task[None]] = None
        self._lock = asyncio.Lock()

        self.status: str = "stopped"  # running | stopped | no_token | error
        self.last_error: str = ""
        self.bot_username: str = ""

    async def start(self) -> None:
        async with self._lock:
            await self._stop_unlocked()
            live = await self.settings_svc.get_live()

            if not live.bot_token or live.bot_token.startswith("123456789:"):
                self.status = "no_token"
                self.last_error = (
                    "BOT_TOKEN is not configured. Set it in Settings on the Dashboard."
                )
                self.bot_username = ""
                logger.warning("Bot not started: BOT_TOKEN missing or placeholder.")
                return

            try:
                self.provider = create_provider(live)
            except Exception as exc:
                self.status = "error"
                self.last_error = f"Provider error: {exc}"
                logger.exception("Failed to initialize SMS provider")
                return

            self.offer_cache.clear()
            self.poller = OTPPoller(
                db=self.db,
                provider=self.provider,
                config=self.config,
                settings_svc=self.settings_svc,
            )

            self.bot = Bot(
                token=live.bot_token,
                default=DefaultBotProperties(parse_mode=ParseMode.HTML),
            )
            self._dp = Dispatcher(storage=MemoryStorage())

            db = self.db
            settings_svc = self.settings_svc

            @self._dp.message(Command("cancel"))
            async def global_cancel(message: Message, state: FSMContext) -> None:
                await state.clear()
                if not message.from_user:
                    return
                cur_live = await settings_svc.get_live()
                user = await db.upsert_user(
                    user_id=message.from_user.id,
                    username=message.from_user.username or "",
                    full_name=message.from_user.full_name or str(message.from_user.id),
                    default_lang=cur_live.default_lang,
                )
                await message.answer(
                    t(user.lang, "cancelled_action"),
                    reply_markup=main_menu_kb(
                        user.lang, is_admin=user.user_id in cur_live.admin_ids
                    ),
                )

            self._dp.include_router(
                build_admin_router(
                    db=self.db, provider=self.provider, settings_svc=self.settings_svc
                )
            )
            self._dp.include_router(
                build_user_router(
                    db=self.db,
                    provider=self.provider,
                    settings_svc=self.settings_svc,
                    offer_cache=self.offer_cache,
                    poller=self.poller,
                )
            )

            try:
                me = await self.bot.get_me()
                self.bot_username = me.username or ""
                await self.bot.delete_webhook(drop_pending_updates=True)
            except Exception as exc:
                self.status = "error"
                self.last_error = f"Telegram connection failed: {exc}"
                logger.exception("Telegram getMe/deleteWebhook failed")
                await self._stop_unlocked()
                return

            self.status = "running"
            self.last_error = ""
            self._task = asyncio.create_task(self._run_polling())
            logger.info(
                "Bot @%s started (store=%s, provider=%s)",
                self.bot_username,
                live.store_name,
                self.provider.name,
            )

    async def _run_polling(self) -> None:
        assert self._dp is not None and self.bot is not None
        try:
            await self._dp.start_polling(self.bot, handle_signals=False)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            self.status = "error"
            self.last_error = str(exc)
            logger.exception("Polling loop crashed")

    async def stop(self) -> None:
        async with self._lock:
            await self._stop_unlocked()
            self.status = "stopped"

    async def _stop_unlocked(self) -> None:
        if self._dp is not None:
            with contextlib.suppress(Exception):
                await self._dp.stop_polling()
        if self._task is not None:
            if not self._task.done():
                self._task.cancel()
                with contextlib.suppress(asyncio.CancelledError, Exception):
                    await self._task
            self._task = None
        if self.poller is not None:
            with contextlib.suppress(Exception):
                await self.poller.stop_all()
            self.poller = None
        if self.provider is not None:
            with contextlib.suppress(Exception):
                await self.provider.close()
            self.provider = None
        if self.bot is not None:
            with contextlib.suppress(Exception):
                await self.bot.session.close()
            self.bot = None
        self._dp = None

    async def restart(self) -> None:
        await self.start()

    async def send_direct_message(self, user_id: int, text: str) -> None:
        if not self.bot:
            raise RuntimeError("Bot is not running.")
        await self.bot.send_message(chat_id=user_id, text=text)

    async def broadcast(self, text: str) -> tuple[int, int]:
        if not self.bot:
            raise RuntimeError("Bot is not running.")
        user_ids = await self.db.get_all_user_ids()
        sent = 0
        failed = 0
        for uid in user_ids:
            try:
                await self.bot.send_message(chat_id=uid, text=text)
                sent += 1
            except Exception:
                failed += 1
            await asyncio.sleep(0.05)
        return sent, failed
