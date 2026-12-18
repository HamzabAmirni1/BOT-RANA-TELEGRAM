"""Lightweight HTTP health-check server for free PaaS hosting (Render, Koyeb, etc.)."""

from __future__ import annotations

import logging
from aiohttp import web

logger = logging.getLogger(__name__)


async def _health(request: web.Request) -> web.Response:
    return web.json_response({"status": "ok", "service": "virtual-numbers-bot"})


async def start_health_server(port: int) -> web.AppRunner:
    app = web.Application()
    app.router.add_get("/", _health)
    app.router.add_get("/health", _health)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=port)
    await site.start()
    logger.info("Health-check server listening on 0.0.0.0:%s", port)
    return runner
