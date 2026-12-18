"""Main entry point for the RANA Virtual Numbers Telegram Bot + Web Control Panel."""

from __future__ import annotations

import asyncio
import logging
import signal
import sys

from bot.config import Config
from bot.database import Database
from bot.manager import BotManager
from bot.settings_service import RuntimeSettingsService
from bot.web import start_web_server


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        stream=sys.stdout,
    )


async def run_app() -> None:
    setup_logging()
    logger = logging.getLogger("main")

    config = Config.from_env()
    db = Database(config.database_path)
    await db.connect()

    settings_svc = RuntimeSettingsService(db=db, base_config=config)
    manager = BotManager(config=config, db=db, settings_svc=settings_svc)

    web_runner = await start_web_server(manager=manager, port=config.port)
    await manager.start()

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except NotImplementedError:
            # Windows event loops do not implement add_signal_handler
            pass

    logger.info("RANA Bot & Web Control Panel ready on port %s", config.port)
    try:
        await stop_event.wait()
    except (KeyboardInterrupt, asyncio.CancelledError):
        pass
    finally:
        logger.info("Shutting down...")
        await manager.stop()
        await web_runner.cleanup()
        await db.close()


if __name__ == "__main__":
    try:
        asyncio.run(run_app())
    except (KeyboardInterrupt, SystemExit):
        pass
