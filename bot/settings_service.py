"""Live runtime settings and customizable service catalog backed by SQLite."""

from __future__ import annotations

import hashlib
import json
import secrets
from dataclasses import dataclass
from typing import Optional

from .config import Config, parse_admin_ids
from .database import Database
from .providers.base import POPULAR_SERVICES, ServiceInfo

DEFAULT_CONFIRM_INSTRUCTIONS = (
    "إذا لم يصل الكود خلال المهلة، يُرد المبلغ بعد حسم حالة الطلب.\n"
    "📌 تعليمات الاستخدام\n"
    "لاتقم بتثبيت الرقم الا بوتساب الرسمي او الاعمال فقط وتاكد انه محدث اخر اصدار\n"
    "بعد الشرا لايمكن استرداد الاموال بمجرد الشرا تصبح انت المسول سوا انحظر الرقم او انسحب لايوجد ضمان\n"
    "ماتراسل منه الا بعد مرور 24 ساعة.❌\n"
    "إقرأ هاام جدا جدا جدا❗️\n"
    "إخلاء المسؤولية.\n"
    "لسنا مسؤولون عن أي رقم يتم بيعه لك سواءً   ، انحظر ، انسحب ، مالنا علاقة ، نحن فقط وسطاء بين المورد والمشتري ،\n"
    "بمجرد وصول الكود إليك ، ينخصم عليك قيمة الرقم ، وعلينا أيضاً من المورد ، ولا نستطيع أن نقوم برفع شكوى ، لأن الخلل من شركة الواتساب ، الخلل ليس مني ولا منك ولا من المورد ، ولذلك يحبّذ إتباع التعليمات ، حتى تستطيع تحافظ على الرقم بشكل صحيح.\n"
    "هل أنت متأكد من الشراء؟"
)


@dataclass(frozen=True)
class LiveSettings:
    store_name: str
    bot_enabled: bool
    bot_token: str
    admin_ids: tuple[int, ...]
    support_username: str
    sms_provider: str
    sms_api_key: str
    sms_api_base_url: str
    price_markup_percent: float
    currency_symbol: str
    default_lang: str
    payment_info: str
    welcome_custom: str
    confirm_instructions: str
    service_rules: dict[str, dict[str, object]]
    custom_services: list[ServiceInfo]


class RuntimeSettingsService:
    """Reads and updates live configuration from SQLite with env fallbacks."""

    def __init__(self, db: Database, base_config: Config) -> None:
        self.db = db
        self.base = base_config

    async def get_live(self) -> LiveSettings:
        raw = await self.db.get_all_settings()

        def pick(key: str, fallback: str) -> str:
            val = raw.get(key)
            return val if val is not None and val != "" else fallback

        admin_str = raw.get("admin_ids")
        admins = (
            parse_admin_ids(admin_str)
            if admin_str is not None and admin_str.strip() != ""
            else self.base.admin_ids
        )

        try:
            markup = float(
                pick("price_markup_percent", str(self.base.price_markup_percent))
            )
        except ValueError:
            markup = self.base.price_markup_percent

        try:
            service_rules = json.loads(raw.get("service_rules", "{}") or "{}")
            if not isinstance(service_rules, dict):
                service_rules = {}
        except json.JSONDecodeError:
            service_rules = {}

        custom_services: list[ServiceInfo] = []
        try:
            raw_custom = json.loads(raw.get("custom_services", "[]") or "[]")
            if isinstance(raw_custom, list):
                for item in raw_custom:
                    if isinstance(item, dict) and item.get("code") and item.get("name"):
                        custom_services.append(
                            ServiceInfo(
                                code=str(item["code"]).strip().lower(),
                                name=str(item["name"]).strip(),
                                emoji=str(item.get("emoji") or "📱").strip(),
                                fivesim_code=str(
                                    item.get("fivesim_code") or item["code"]
                                ).strip(),
                                sms_activate_code=str(
                                    item.get("sms_activate_code") or item["code"]
                                ).strip(),
                            )
                        )
        except json.JSONDecodeError:
            pass

        return LiveSettings(
            store_name=pick("store_name", self.base.store_name),
            bot_enabled=raw.get("bot_enabled", "1") != "0",
            bot_token=pick("bot_token", self.base.bot_token),
            admin_ids=admins,
            support_username=pick("support_username", self.base.support_username).lstrip("@"),
            sms_provider=pick("sms_provider", self.base.sms_provider).lower(),
            sms_api_key=raw.get("sms_api_key", self.base.sms_api_key),
            sms_api_base_url=raw.get("sms_api_base_url", self.base.sms_api_base_url),
            price_markup_percent=markup,
            currency_symbol=pick("currency_symbol", self.base.currency_symbol),
            default_lang=pick("default_lang", self.base.default_lang).lower(),
            payment_info=raw.get("payment_info", self.base.payment_info),
            welcome_custom=raw.get("welcome_custom", ""),
            confirm_instructions=raw.get(
                "confirm_instructions", DEFAULT_CONFIRM_INSTRUCTIONS
            ),
            service_rules=service_rules,
            custom_services=custom_services,
        )

    def get_active_services(self, live: LiveSettings) -> list[ServiceInfo]:
        all_services = list(POPULAR_SERVICES) + list(live.custom_services)
        result: list[ServiceInfo] = []
        for svc in all_services:
            rule = live.service_rules.get(svc.code, {})
            if rule.get("enabled", True) is False:
                continue
            custom_name = str(rule.get("name") or "").strip()
            custom_emoji = str(rule.get("emoji") or "").strip()
            if custom_name or custom_emoji:
                result.append(
                    ServiceInfo(
                        code=svc.code,
                        name=custom_name or svc.name,
                        emoji=custom_emoji or svc.emoji,
                        fivesim_code=svc.fivesim_code,
                        sms_activate_code=svc.sms_activate_code,
                    )
                )
            else:
                result.append(svc)
        return result

    def find_service(
        self, live: LiveSettings, code: str
    ) -> Optional[ServiceInfo]:
        for svc in list(POPULAR_SERVICES) + list(live.custom_services):
            if svc.code == code:
                rule = live.service_rules.get(svc.code, {})
                custom_name = str(rule.get("name") or "").strip()
                custom_emoji = str(rule.get("emoji") or "").strip()
                return ServiceInfo(
                    code=svc.code,
                    name=custom_name or svc.name,
                    emoji=custom_emoji or svc.emoji,
                    fivesim_code=svc.fivesim_code,
                    sms_activate_code=svc.sms_activate_code,
                )
        return None

    def compute_price(
        self, live: LiveSettings, base_cost: float, service_code: str
    ) -> float:
        rule = live.service_rules.get(service_code, {})
        fixed = rule.get("fixed_price")
        if fixed not in (None, "", 0, "0"):
            try:
                val = float(fixed)
                if val > 0:
                    return round(val, 3)
            except (TypeError, ValueError):
                pass
        multiplier = 1.0 + max(0.0, live.price_markup_percent) / 100.0
        return round(max(0.001, base_cost * multiplier), 3)

    # ---------- Dashboard Password Helpers ----------

    async def has_dashboard_password(self) -> bool:
        if self.base.dashboard_password:
            return True
        return bool(await self.db.get_setting("dashboard_password_hash"))

    async def set_dashboard_password(self, password: str) -> None:
        salt = secrets.token_hex(16)
        digest = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
        await self.db.set_setting("dashboard_password_hash", f"{salt}${digest}")

    async def verify_dashboard_password(self, password: str) -> bool:
        if self.base.dashboard_password:
            return secrets.compare_digest(password, self.base.dashboard_password)
        stored = await self.db.get_setting("dashboard_password_hash", "")
        if not stored or "$" not in stored:
            return False
        salt, expected = stored.split("$", 1)
        digest = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
        return secrets.compare_digest(digest, expected)
