"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


def _parse_admin_ids(raw: str) -> tuple[int, ...]:
    ids: list[int] = []
    for part in raw.split(","):
        cleaned = part.strip()
        if cleaned.isdigit():
            ids.append(int(cleaned))
    return tuple(ids)


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_ids: tuple[int, ...]
    support_username: str
    sms_provider: str
    sms_api_key: str
    sms_api_base_url: str
    price_markup_percent: float
    currency_symbol: str
    payment_info: str
    database_path: str
    port: int
    default_lang: str = "ar"
    otp_poll_interval_sec: int = 5
    otp_timeout_sec: int = 420

    @classmethod
    def from_env(cls) -> "Config":
        token = os.getenv("BOT_TOKEN", "").strip()
        if not token:
            raise RuntimeError(
                "BOT_TOKEN is missing. Set it in .env or environment variables."
            )

        raw_payment = os.getenv(
            "PAYMENT_INFO",
            "CIH Bank / CashPlus / Binance Pay (USDT)\nContact support after payment.",
        )
        # Allow escaped \n in .env files
        payment_info = raw_payment.replace("\\n", "\n")

        return cls(
            bot_token=token,
            admin_ids=_parse_admin_ids(os.getenv("ADMIN_IDS", "")),
            support_username=os.getenv("SUPPORT_USERNAME", "support").lstrip("@").strip(),
            sms_provider=os.getenv("SMS_PROVIDER", "demo").strip().lower(),
            sms_api_key=os.getenv("SMS_API_KEY", "").strip(),
            sms_api_base_url=os.getenv("SMS_API_BASE_URL", "").strip(),
            price_markup_percent=float(os.getenv("PRICE_MARKUP_PERCENT", "25")),
            currency_symbol=os.getenv("CURRENCY_SYMBOL", "$").strip() or "$",
            payment_info=payment_info,
            database_path=os.getenv("DATABASE_PATH", "bot_data.db").strip(),
            port=int(os.getenv("PORT", "8080")),
            default_lang=os.getenv("DEFAULT_LANG", "ar").strip().lower() or "ar",
        )

    def apply_markup(self, base_cost: float) -> float:
        """Apply configured profit margin and round to 2 decimals."""
        multiplier = 1.0 + max(0.0, self.price_markup_percent) / 100.0
        return round(max(0.01, base_cost * multiplier), 2)
