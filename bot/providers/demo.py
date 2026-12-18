"""Built-in demo provider for testing the entire bot flow without an API key."""

from __future__ import annotations

import random
import time
import uuid

from .base import (
    ActivationOrder,
    CountryOffer,
    ProviderError,
    SMSCheckResult,
    SMSProvider,
    ServiceInfo,
)

DEMO_COUNTRIES: tuple[tuple[str, str, str, float, int], ...] = (
    ("ye", "🇾🇪 اليمن", "+967", 0.608, 35),
    ("ma", "🇲🇦 المغرب", "+212", 0.45, 42),
    ("us", "🇺🇸 أمريكا", "+1", 0.35, 180),
    ("gb", "🇬🇧 بريطانيا", "+44", 0.40, 95),
    ("fr", "🇫🇷 فرنسا", "+33", 0.55, 64),
    ("de", "🇩🇪 ألمانيا", "+49", 0.60, 50),
    ("id", "🇮🇩 إندونيسيا", "+62", 0.15, 320),
    ("br", "🇧🇷 البرازيل", "+55", 0.25, 110),
    ("nl", "🇳🇱 هولندا", "+31", 0.50, 75),
    ("es", "🇪🇸 إسبانيا", "+34", 0.52, 48),
    ("ca", "🇨🇦 كندا", "+1", 0.38, 88),
)


class DemoProvider(SMSProvider):
    name = "demo"

    def __init__(self, sms_delay_sec: float = 6.0) -> None:
        self.sms_delay_sec = sms_delay_sec
        self._orders: dict[str, dict[str, object]] = {}

    async def get_balance(self) -> float:
        return 999.00

    async def get_countries_for_service(self, service: ServiceInfo) -> list[CountryOffer]:
        return [
            CountryOffer(
                country_code=code,
                country_name=label,
                cost=cost,
                count=count,
            )
            for code, label, _, cost, count in DEMO_COUNTRIES
        ]

    async def buy_number(
        self, service: ServiceInfo, country_code: str
    ) -> ActivationOrder:
        match = next(
            (c for c in DEMO_COUNTRIES if c[0] == country_code),
            None,
        )
        if not match:
            raise ProviderError(f"Unknown demo country: {country_code}")

        _, _, dial_code, cost, _ = match
        suffix = "".join(str(random.randint(0, 9)) for _ in range(9))
        phone = f"{dial_code}{suffix}"
        order_id = f"demo_{uuid.uuid4().hex[:10]}"
        code = f"{random.randint(100000, 999999)}"
        self._orders[order_id] = {
            "service": service.name,
            "phone": phone,
            "code": code,
            "created_at": time.monotonic(),
            "cancelled": False,
        }
        return ActivationOrder(order_id=order_id, phone_number=phone, cost=cost)

    async def check_sms(self, provider_order_id: str) -> SMSCheckResult:
        order = self._orders.get(provider_order_id)
        if not order:
            return SMSCheckResult(status="cancelled")
        if order["cancelled"]:
            return SMSCheckResult(status="cancelled")

        elapsed = time.monotonic() - float(order["created_at"])
        if elapsed < self.sms_delay_sec:
            return SMSCheckResult(status="waiting")

        code = str(order["code"])
        service = str(order["service"])
        return SMSCheckResult(
            status="received",
            code=code,
            full_text=f"[{service}] Your verification code is: {code} (Demo Mode)",
        )

    async def cancel_number(self, provider_order_id: str) -> bool:
        order = self._orders.get(provider_order_id)
        if not order:
            return False
        order["cancelled"] = True
        return True
