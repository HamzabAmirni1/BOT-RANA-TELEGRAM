"""SMS-Activate (and compatible clone) async API provider implementation."""

from __future__ import annotations

import json
from typing import Optional
import aiohttp

from .base import (
    ActivationOrder,
    CountryOffer,
    ProviderError,
    SMSCheckResult,
    SMSProvider,
    ServiceInfo,
)

# Common SMS-Activate numeric country IDs
SMS_ACTIVATE_COUNTRIES: dict[str, str] = {
    "0": "🇷🇺 Russia",
    "1": "🇺🇦 Ukraine",
    "2": "🇰🇿 Kazakhstan",
    "6": "🇮🇩 Indonesia",
    "7": "🇲🇾 Malaysia",
    "10": "🇻🇳 Vietnam",
    "12": "🇺🇸 USA (Virtual)",
    "14": "🇭🇰 Hong Kong",
    "15": "🇵🇱 Poland",
    "16": "🇬🇧 United Kingdom",
    "21": "🇪🇬 Egypt",
    "22": "🇮🇳 India",
    "32": "🇷🇴 Romania",
    "33": "🇨🇴 Colombia",
    "36": "🇨🇦 Canada",
    "37": "🇲🇦 Morocco",
    "38": "🇬🇭 Ghana",
    "40": "🇺🇿 Uzbekistan",
    "43": "🇩🇪 Germany",
    "48": "🇳🇱 Netherlands",
    "52": "🇹🇭 Thailand",
    "54": "🇲🇽 Mexico",
    "56": "🇪🇸 Spain",
    "62": "🇹🇷 Turkey",
    "73": "🇧🇷 Brazil",
    "78": "🇫🇷 France",
    "86": "🇮🇹 Italy",
    "117": "🇵🇹 البرتغال",
    "151": "🇾🇪 اليمن",
    "187": "🇺🇸 أمريكا (Real)",
}


class SMSActivateProvider(SMSProvider):
    name = "sms_activate"
    DEFAULT_BASE_URL = "https://api.sms-activate.ae/stubs/handler_api.php"

    def __init__(self, api_key: str, base_url: str = "") -> None:
        if not api_key:
            raise ValueError(
                "SMS_API_KEY is required when SMS_PROVIDER=sms_activate."
            )
        self.api_key = api_key
        self.base_url = base_url.strip() or self.DEFAULT_BASE_URL
        self._session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=20)
            )
        return self._session

    async def _call(self, **params: str) -> str:
        session = await self._get_session()
        query = {"api_key": self.api_key, **params}
        async with session.get(self.base_url, params=query) as resp:
            text = (await resp.text()).strip()
            if resp.status >= 400:
                raise ProviderError(f"SMS-Activate HTTP {resp.status}: {text[:200]}")
            return text

    async def get_balance(self) -> float:
        text = await self._call(action="getBalance")
        if text.startswith("ACCESS_BALANCE:"):
            return float(text.split(":", 1)[1])
        raise ProviderError(f"SMS-Activate balance error: {text}")

    async def get_countries_for_service(self, service: ServiceInfo) -> list[CountryOffer]:
        text = await self._call(
            action="getPrices", service=service.sms_activate_code
        )
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ProviderError(f"SMS-Activate prices error: {text[:150]}") from exc

        offers: list[CountryOffer] = []
        if not isinstance(data, dict):
            return offers

        for country_id, services in data.items():
            if not isinstance(services, dict):
                continue
            info = services.get(service.sms_activate_code)
            if not isinstance(info, dict):
                continue
            count = int(info.get("count", 0) or 0)
            cost = info.get("cost")
            if count > 0 and cost is not None:
                label = SMS_ACTIVATE_COUNTRIES.get(
                    str(country_id), f"🌍 Country #{country_id}"
                )
                offers.append(
                    CountryOffer(
                        country_code=str(country_id),
                        country_name=label,
                        cost=float(cost),
                        count=count,
                    )
                )

        offers.sort(key=lambda o: o.cost)
        return offers[:40]

    async def buy_number(
        self, service: ServiceInfo, country_code: str
    ) -> ActivationOrder:
        text = await self._call(
            action="getNumber",
            service=service.sms_activate_code,
            country=country_code,
        )
        if text.startswith("ACCESS_NUMBER:"):
            parts = text.split(":", 2)
            if len(parts) == 3:
                phone = parts[2]
                if not phone.startswith("+"):
                    phone = f"+{phone}"
                return ActivationOrder(
                    order_id=parts[1],
                    phone_number=phone,
                    cost=0.0,
                )
        raise ProviderError(f"SMS-Activate buy error: {text}")

    async def check_sms(self, provider_order_id: str) -> SMSCheckResult:
        text = await self._call(action="getStatus", id=provider_order_id)
        if text.startswith("STATUS_OK:"):
            code = text.split(":", 1)[1].strip()
            return SMSCheckResult(status="received", code=code, full_text=code)
        if text in {"STATUS_CANCEL"}:
            return SMSCheckResult(status="cancelled")
        return SMSCheckResult(status="waiting")

    async def cancel_number(self, provider_order_id: str) -> bool:
        text = await self._call(action="setStatus", status="8", id=provider_order_id)
        return text.startswith("ACCESS_")

    async def finish_number(self, provider_order_id: str) -> None:
        try:
            await self._call(action="setStatus", status="6", id=provider_order_id)
        except ProviderError:
            pass

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()
