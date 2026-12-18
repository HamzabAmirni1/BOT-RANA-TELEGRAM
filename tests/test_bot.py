"""Unit tests for database, config, providers, localization, and keyboards."""

from __future__ import annotations

import asyncio
import os
import tempfile
import unittest

from bot.config import Config
from bot.database import Database
from bot.keyboards import main_menu_kb, services_kb
from bot.locales import SUPPORTED_LANGS, TEXTS, t
from bot.providers import DemoProvider, SERVICE_BY_CODE, create_provider


class BotTestSuite(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self._tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self._tmp.close()
        self.db = Database(self._tmp.name)
        await self.db.connect()

    async def asyncTearDown(self) -> None:
        await self.db.close()
        if os.path.exists(self._tmp.name):
            os.unlink(self._tmp.name)

    def test_config_markup(self) -> None:
        cfg = Config(
            bot_token="123:abc",
            admin_ids=(1,),
            support_username="admin",
            sms_provider="demo",
            sms_api_key="",
            sms_api_base_url="",
            price_markup_percent=25.0,
            currency_symbol="$",
            payment_info="CIH",
            database_path="bot_data.db",
            port=8080,
        )
        self.assertEqual(cfg.apply_markup(1.0), 1.25)
        self.assertEqual(cfg.apply_markup(0.40), 0.50)
        self.assertIsInstance(create_provider(cfg), DemoProvider)

    def test_localization_completeness(self) -> None:
        en_keys = set(TEXTS["en"].keys())
        for lang in SUPPORTED_LANGS:
            self.assertEqual(set(TEXTS[lang].keys()), en_keys)
        ar_welcome = t(
            "ar", "welcome", name="Hamza", balance=5.0, currency="$", provider="demo"
        )
        self.assertIn("Hamza", ar_welcome)
        self.assertIn("5.00", ar_welcome)

    async def test_health_server_and_router_imports(self) -> None:
        import aiohttp
        import main as bot_main  # noqa: F401
        from bot.web import start_health_server

        runner = await start_health_server(0)
        try:
            site = next(iter(runner.sites))
            port = site._server.sockets[0].getsockname()[1]
            async with aiohttp.ClientSession() as session:
                async with session.get(f"http://127.0.0.1:{port}/health") as resp:
                    self.assertEqual(resp.status, 200)
                    payload = await resp.json()
                    self.assertEqual(payload["status"], "ok")
        finally:
            await runner.cleanup()

    def test_keyboards(self) -> None:
        kb_user = main_menu_kb("ar", is_admin=False)
        kb_admin = main_menu_kb("ar", is_admin=True)
        self.assertEqual(len(kb_admin.inline_keyboard), len(kb_user.inline_keyboard) + 1)

        svc_kb = services_kb("en", page=0)
        self.assertTrue(len(svc_kb.inline_keyboard) >= 2)

    async def test_database_atomic_balance_and_orders(self) -> None:
        user = await self.db.upsert_user(1001, "hamza", "Hamza Amirni", "ar")
        self.assertEqual(user.balance, 0.0)

        # Cannot deduct without balance
        self.assertFalse(await self.db.deduct_balance(1001, 1.0))

        # Deposit & admin approval
        dep = await self.db.create_deposit(1001, 10.0, "CIH REF 999", None)
        resolved = await self.db.resolve_deposit(dep.id, approve=True)
        self.assertIsNotNone(resolved)
        self.assertEqual(resolved.status, "approved")

        # Double-approval is idempotent / rejected
        self.assertIsNone(await self.db.resolve_deposit(dep.id, approve=True))

        updated_user = await self.db.get_user(1001)
        self.assertAlmostEqual(updated_user.balance, 10.0)

        # Deduct and create order
        self.assertTrue(await self.db.deduct_balance(1001, 1.5))
        order = await self.db.create_order(
            user_id=1001,
            provider="demo",
            provider_order_id="demo_1",
            service_code="whatsapp",
            service_name="WhatsApp",
            country_code="ma",
            country_name="Morocco",
            phone_number="+212600000000",
            price=1.5,
        )
        self.assertEqual(order.status, "pending")

        # Cancel & refund
        self.assertTrue(await self.db.mark_order_cancelled(order.id))
        await self.db.credit_balance(1001, 1.5, is_refund=True)
        refunded_user = await self.db.get_user(1001)
        self.assertAlmostEqual(refunded_user.balance, 10.0)
        self.assertAlmostEqual(refunded_user.total_spent, 0.0)

    async def test_demo_provider_lifecycle(self) -> None:
        provider = DemoProvider(sms_delay_sec=0.05)
        svc = SERVICE_BY_CODE["whatsapp"]
        offers = await provider.get_countries_for_service(svc)
        self.assertTrue(len(offers) > 0)

        activation = await provider.buy_number(svc, offers[0].country_code)
        self.assertTrue(activation.phone_number.startswith("+"))

        first_check = await provider.check_sms(activation.order_id)
        self.assertEqual(first_check.status, "waiting")

        await asyncio.sleep(0.08)
        second_check = await provider.check_sms(activation.order_id)
        self.assertEqual(second_check.status, "received")
        self.assertIsNotNone(second_check.code)
        self.assertEqual(len(second_check.code), 6)


if __name__ == "__main__":
    unittest.main()
