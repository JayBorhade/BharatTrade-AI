"""Validated defaults for the Indian-market prototype."""
from dataclasses import dataclass
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")

@dataclass(frozen=True)
class TradingConfig:
    exchange: str = "NSE"
    currency: str = "INR"
    timezone: str = "Asia/Kolkata"
    market_open: str = "09:15"
    market_close: str = "15:30"
    paper_trading: bool = True
    live_orders_enabled: bool = False

DEFAULT_CONFIG = TradingConfig()
