"""Main entry point for the Virtual Numbers Telegram Bot."""

from __future__ import annotations

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message

from bot.config import Config
from bot.database import Database
from bot.handlers.admin import build_admin_router
from bot.handlers.user import build_user_router
from bot.keyboards import main_menu_kb
from bot.locales import t
from bot.providers import create_provider
from bot.services.poller import OTPPoller, OfferCache
from bot.web import start_health_server


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        stream=sys.stdout,
    )


async def run_bot() -> None:
    setup_logging()
    logger = logging.getLogger("main")

    config = Config.from_env()
    db = Database(config.database_path)
    await db.connect()

    provider = create_provider(config)
    offer_cache = OfferCache(ttl_sec=60.0)
    poller = OTPPoller(db=db, provider=provider, config=config)

    bot = Bot(
        token=config.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())

    @dp.message(Command("cancel"))
    async def global_cancel(message: Message, state: FSMContext) -> None:
        await state.clear()
        if not message.from_user:
            return
        user = await db.upsert_user(
            user_id=message.from_user.id,
            username=message.from_user.username or "",
            full_name=message.from_user.full_name or str(message.from_user.id),
            default_lang=config.default_lang,
        )
        await message.answer(
            t(user.lang, "cancelled_action"),
            reply_markup=main_menu_kb(
                user.lang, is_admin=user.user_id in config.admin_ids
            ),
        )

    dp.include_router(build_admin_router(db=db, provider=provider, config=config))
    dp.include_router(
        build_user_router(
            db=db,
            provider=provider,
            config=config,
            offer_cache=offer_cache,
            poller=poller,
        )
    )

    health_runner = await start_health_server(config.port)
    logger.info(
        "Starting bot with provider=%s, admins=%s",
        provider.name,
        config.admin_ids,
    )

    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        logger.info("Shutting down bot...")
        await poller.stop_all()
        await health_runner.cleanup()
        await provider.close()
        await db.close()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(run_bot())
    except (KeyboardInterrupt, SystemExit):
        pass
