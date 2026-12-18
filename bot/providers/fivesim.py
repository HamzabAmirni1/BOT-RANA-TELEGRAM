"""5sim.net async API provider implementation."""

from __future__ import annotations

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

COUNTRY_LABELS: dict[str, str] = {
    "yemen": "🇾🇪 اليمن",
    "morocco": "🇲🇦 المغرب",
    "usa": "🇺🇸 أمريكا",
    "england": "🇬🇧 بريطانيا",
    "france": "🇫🇷 فرنسا",
    "germany": "🇩🇪 ألمانيا",
    "indonesia": "🇮🇩 إندونيسيا",
    "brazil": "🇧🇷 البرازيل",
    "netherlands": "🇳🇱 هولندا",
    "spain": "🇪🇸 إسبانيا",
    "canada": "🇨🇦 كندا",
    "india": "🇮🇳 الهند",
    "russia": "🇷🇺 روسيا",
    "turkey": "🇹🇷 تركيا",
    "egypt": "🇪🇬 مصر",
    "philippines": "🇵🇭 الفلبين",
    "vietnam": "🇻🇳 فيتنام",
    "poland": "🇵🇱 بولندا",
    "italy": "🇮🇹 إيطاليا",
    "portugal": "🇵🇹 البرتغال",
    "romania": "🇷🇴 رومانيا",
    "colombia": "🇨🇴 كولومبيا",
    "mexico": "🇲🇽 المكسيك",
}


class FiveSimProvider(SMSProvider):
    name = "5sim"
    BASE_URL = "https://5sim.net/v1"

    def __init__(self, api_key: str) -> None:
        if not api_key:
            raise ValueError("SMS_API_KEY is required when SMS_PROVIDER=5sim.")
        self.api_key = api_key
        self._session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=20),
                headers={"Accept": "application/json"},
            )
        return self._session

    async def _request(
        self, method: str, path: str, *, auth: bool = True
    ) -> dict | list:
        session = await self._get_session()
        headers = {}
        if auth:
            headers["Authorization"] = f"Bearer {self.api_key}"
        url = f"{self.BASE_URL}{path}"
        async with session.request(method, url, headers=headers) as resp:
            text = await resp.text()
            if resp.status >= 400:
                raise ProviderError(f"5sim HTTP {resp.status}: {text[:200]}")
            try:
                return await resp.json(content_type=None)
            except Exception as exc:
                raise ProviderError(f"5sim invalid JSON: {text[:150]}") from exc

    async def get_balance(self) -> float:
        data = await self._request("GET", "/user/profile", auth=True)
        if not isinstance(data, dict) or "balance" not in data:
            raise ProviderError("5sim balance unavailable")
        return float(data["balance"])

    async def get_countries_for_service(self, service: ServiceInfo) -> list[CountryOffer]:
        data = await self._request(
            "GET", f"/guest/prices?product={service.fivesim_code}", auth=False
        )
        if not isinstance(data, dict):
            return []

        product_map = data.get(service.fivesim_code, {})
        if not isinstance(product_map, dict):
            return []

        offers: list[CountryOffer] = []
        for country_key, operators in product_map.items():
            if not isinstance(operators, dict):
                continue
            best_cost: Optional[float] = None
            total_count = 0
            for op_info in operators.values():
                if not isinstance(op_info, dict):
                    continue
                cnt = int(op_info.get("count", 0) or 0)
                cost = op_info.get("cost")
                if cnt > 0 and cost is not None:
                    total_count += cnt
                    c_val = float(cost)
                    if best_cost is None or c_val < best_cost:
                        best_cost = c_val
            if best_cost is not None and total_count > 0:
                label = COUNTRY_LABELS.get(
                    country_key.lower(), f"🌍 {country_key.title()}"
                )
                offers.append(
                    CountryOffer(
                        country_code=country_key,
                        country_name=label,
                        cost=best_cost,
                        count=total_count,
                    )
                )

        offers.sort(key=lambda o: o.cost)
        return offers[:40]

    async def buy_number(
        self, service: ServiceInfo, country_code: str
    ) -> ActivationOrder:
        data = await self._request(
            "GET",
            f"/user/buy/activation/{country_code}/any/{service.fivesim_code}",
            auth=True,
        )
        if not isinstance(data, dict) or "phone" not in data:
            raise ProviderError(f"5sim unexpected buy response: {data}")
        return ActivationOrder(
            order_id=str(data["id"]),
            phone_number=str(data["phone"]),
            cost=float(data.get("price", 0.0)),
        )

    async def check_sms(self, provider_order_id: str) -> SMSCheckResult:
        data = await self._request(
            "GET", f"/user/check/{provider_order_id}", auth=True
        )
        if not isinstance(data, dict):
            return SMSCheckResult(status="waiting")

        status = str(data.get("status", "")).upper()
        sms_list = data.get("sms") or []
        if sms_list and isinstance(sms_list, list):
            latest = sms_list[-1]
            code = str(latest.get("code") or "").strip()
            text = str(latest.get("text") or code).strip()
            if code:
                return SMSCheckResult(status="received", code=code, full_text=text)

        if status in {"CANCELED", "CANCELLED", "TIMEOUT", "BANNED"}:
            return SMSCheckResult(status="cancelled")
        return SMSCheckResult(status="waiting")

    async def cancel_number(self, provider_order_id: str) -> bool:
        try:
            await self._request("GET", f"/user/cancel/{provider_order_id}", auth=True)
            return True
        except ProviderError:
            return False

    async def finish_number(self, provider_order_id: str) -> None:
        try:
            await self._request("GET", f"/user/finish/{provider_order_id}", auth=True)
        except ProviderError:
            pass

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()
