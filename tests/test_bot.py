"""Unit tests for database, config, settings service, providers, keyboards, and web dashboard."""

from __future__ import annotations

import asyncio
import os
import tempfile
import unittest

import aiohttp

from bot.config import Config
from bot.database import Database
from bot.keyboards import main_menu_kb, services_kb
from bot.locales import SUPPORTED_LANGS, TEXTS, t
from bot.manager import BotManager
from bot.providers import DemoProvider, POPULAR_SERVICES, SERVICE_BY_CODE, create_provider
from bot.settings_service import RuntimeSettingsService
from bot.web import start_web_server


class BotTestSuite(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self._tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self._tmp.close()
        self.db = Database(self._tmp.name)
        await self.db.connect()
        self.cfg = Config(
            bot_token="123:abc",
            admin_ids=(1,),
            support_username="RANA",
            store_name="RANA",
            sms_provider="demo",
            sms_api_key="",
            sms_api_base_url="",
            price_markup_percent=25.0,
            currency_symbol="$",
            payment_info="CIH",
            database_path=self._tmp.name,
            port=7860,
            dashboard_password="",
        )
        self.settings_svc = RuntimeSettingsService(self.db, self.cfg)

    async def asyncTearDown(self) -> None:
        await self.db.close()
        if os.path.exists(self._tmp.name):
            os.unlink(self._tmp.name)

    def test_config_markup(self) -> None:
        self.assertEqual(self.cfg.apply_markup(1.0), 1.25)
        self.assertEqual(self.cfg.apply_markup(0.40), 0.5)
        self.assertEqual(self.cfg.apply_markup(0.608), 0.76)
        self.assertIsInstance(create_provider(self.cfg), DemoProvider)

    def test_localization_completeness(self) -> None:
        en_keys = set(TEXTS["en"].keys())
        for lang in SUPPORTED_LANGS:
            self.assertEqual(set(TEXTS[lang].keys()), en_keys)
        ar_welcome = t(
            "ar",
            "welcome",
            name="Hamza",
            store_name="RANA",
            balance=5.0,
            currency="$",
            provider="demo",
        )
        self.assertIn("Hamza", ar_welcome)
        self.assertIn("RANA", ar_welcome)
        self.assertIn("5.000", ar_welcome)

    def test_keyboards(self) -> None:
        kb_user = main_menu_kb("ar", is_admin=False)
        kb_admin = main_menu_kb("ar", is_admin=True)
        self.assertEqual(len(kb_admin.inline_keyboard), len(kb_user.inline_keyboard) + 1)

        svc_kb = services_kb("en", list(POPULAR_SERVICES), page=0)
        self.assertTrue(len(svc_kb.inline_keyboard) >= 2)

    async def test_live_settings_and_custom_services(self) -> None:
        live = await self.settings_svc.get_live()
        self.assertEqual(live.store_name, "RANA")
        self.assertIn("إخلاء المسؤولية", live.confirm_instructions)

        await self.db.set_setting("store_name", "RANA VIP")
        updated = await self.settings_svc.get_live()
        self.assertEqual(updated.store_name, "RANA VIP")

    async def test_database_atomic_balance_and_orders(self) -> None:
        user = await self.db.upsert_user(1001, "hamza", "Hamza Amirni", "ar")
        self.assertEqual(user.balance, 0.0)
        self.assertFalse(await self.db.deduct_balance(1001, 1.0))

        dep = await self.db.create_deposit(1001, 10.0, "CIH REF 999", None)
        resolved = await self.db.resolve_deposit(dep.id, approve=True)
        self.assertIsNotNone(resolved)
        self.assertEqual(resolved.status, "approved")
        self.assertIsNone(await self.db.resolve_deposit(dep.id, approve=True))

        updated_user = await self.db.get_user(1001)
        self.assertAlmostEqual(updated_user.balance, 10.0)

        self.assertTrue(await self.db.deduct_balance(1001, 0.76))
        order = await self.db.create_order(
            user_id=1001,
            provider="demo",
            provider_order_id="demo_1",
            service_code="whatsapp",
            service_name="WhatsApp",
            country_code="ye",
            country_name="🇾🇪 اليمن",
            phone_number="+967700000000",
            price=0.76,
        )
        self.assertEqual(order.status, "pending")

        self.assertTrue(await self.db.mark_order_cancelled(order.id))
        await self.db.credit_balance(1001, 0.76, is_refund=True)
        refunded_user = await self.db.get_user(1001)
        self.assertAlmostEqual(refunded_user.balance, 10.0)
        self.assertAlmostEqual(refunded_user.total_spent, 0.0)

    async def test_demo_provider_lifecycle(self) -> None:
        provider = DemoProvider(sms_delay_sec=0.05)
        svc = SERVICE_BY_CODE["whatsapp"]
        offers = await provider.get_countries_for_service(svc)
        self.assertTrue(len(offers) > 0)
        self.assertEqual(offers[0].country_code, "ye")

        activation = await provider.buy_number(svc, offers[0].country_code)
        self.assertTrue(activation.phone_number.startswith("+967"))

        first_check = await provider.check_sms(activation.order_id)
        self.assertEqual(first_check.status, "waiting")

        await asyncio.sleep(0.08)
        second_check = await provider.check_sms(activation.order_id)
        self.assertEqual(second_check.status, "received")
        self.assertIsNotNone(second_check.code)
        self.assertEqual(len(second_check.code), 6)

    async def test_web_dashboard_auth_and_api(self) -> None:
        import main as bot_main  # noqa: F401

        manager = BotManager(
            config=self.cfg, db=self.db, settings_svc=self.settings_svc
        )
        runner = await start_web_server(manager=manager, port=0)
        try:
            site = next(iter(runner.sites))
            port = site._server.sockets[0].getsockname()[1]
            base = f"http://127.0.0.1:{port}"
            async with aiohttp.ClientSession(
                cookie_jar=aiohttp.CookieJar(unsafe=True)
            ) as session:
                async with session.get(f"{base}/health") as resp:
                    self.assertEqual(resp.status, 200)
                    payload = await resp.json()
                    self.assertEqual(payload["status"], "ok")

                # Protected endpoint blocked before login
                async with session.get(f"{base}/api/overview") as resp:
                    self.assertEqual(resp.status, 401)

                # First-time password setup
                async with session.post(
                    f"{base}/api/setup-password", json={"password": "secret123"}
                ) as resp:
                    self.assertEqual(resp.status, 200)

                # Overview works once authenticated
                async with session.get(f"{base}/api/overview") as resp:
                    self.assertEqual(resp.status, 200)
                    ov = await resp.json()
                    self.assertEqual(ov["store_name"], "RANA")

                # Update store name & add custom service via API
                async with session.post(
                    f"{base}/api/settings", json={"store_name": "RANA PRO"}
                ) as resp:
                    self.assertEqual(resp.status, 200)

                async with session.post(
                    f"{base}/api/services/add",
                    json={"code": "shein", "name": "SHEIN", "emoji": "👗"},
                ) as resp:
                    self.assertEqual(resp.status, 200)

                live = await self.settings_svc.get_live()
                self.assertEqual(live.store_name, "RANA PRO")
                self.assertTrue(any(s.code == "shein" for s in live.custom_services))
        finally:
            await manager.stop()
            await runner.cleanup()


if __name__ == "__main__":
    unittest.main()
