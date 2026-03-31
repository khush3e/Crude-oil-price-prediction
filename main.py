import csv
import os
import time
from datetime import datetime, timezone
from typing import Optional

import feedparser
import yfinance as yf


WTI_TICKER = "CL=F"   # WTI Crude Oil Futures
BRENT_TICKER = "BZ=F" # Brent Crude Oil Futures

CSV_PATH = os.getenv("OIL_CSV_PATH", "oil_prices.csv")

REUTERS_BUSINESS_RSS = os.getenv(
    "REUTERS_BUSINESS_RSS",
    "https://rss.app/feeds/62464197e8574163989304.xml",
)
CNBC_ENERGY_RSS = os.getenv(
    "CNBC_ENERGY_RSS",
    "https://www.cnbc.com/id/10000109/device/rss/rss.html",
)


def _safe_last_price(ticker: yf.Ticker) -> Optional[float]:
    info = getattr(ticker, "fast_info", None) or {}
    last = info.get("last_price")
    if last is not None:
        return float(last)

    # Fallback to recent close if fast_info is missing.
    hist = ticker.history(period="1d", interval="1m")
    if hist is None or hist.empty:
        return None
    return float(hist["Close"].iloc[-1])


def ensure_csv_header(path: str) -> None:
    if os.path.exists(path):
        return
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "timestamp_utc",
                "timestamp_local",
                "wti",
                "brent",
            ]
        )


def append_price_row(path: str, wti: Optional[float], brent: Optional[float]) -> None:
    now_utc = datetime.now(timezone.utc).isoformat()
    now_local = datetime.now().isoformat()
    with open(path, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([now_utc, now_local, wti, brent])


def print_headlines() -> None:
    feeds = []
    if REUTERS_BUSINESS_RSS:
        feeds.append(("Reuters Business", REUTERS_BUSINESS_RSS))
    if CNBC_ENERGY_RSS:
        feeds.append(("CNBC Energy", CNBC_ENERGY_RSS))

    if not feeds:
        print("No RSS feeds configured yet.")
        print("Set REUTERS_BUSINESS_RSS and CNBC_ENERGY_RSS and rerun.")
        return

    keywords = [
        "oil",
        "crude",
        "brent",
        "wti",
        "energy",
        "opec",
        "opec+",
        "rig",
        "drilling",
        "production",
        "output",
        "supply",
        "refinery",
        "refining",
        "pipeline",
        "sanction",
        "geopolitical",
        "gas",
    ]

    print("Fetching headlines...")
    for name, url in feeds:
        parsed = feedparser.parse(url)
        filtered = []
        for entry in parsed.entries:
            title = entry.get("title", "(no title)")
            title_lc = title.lower()
            if any(k in title_lc for k in keywords):
                filtered.append(title)

        print(f"\n{name} ({len(filtered)} matched)")
        for title in filtered[:10]:
            print(f"- {title}")


def track_prices() -> None:
    print("Starting Live Oil Tracker (1-minute cadence)")
    ensure_csv_header(CSV_PATH)
    try:
        while True:
            wti = _safe_last_price(yf.Ticker(WTI_TICKER))
            brent = _safe_last_price(yf.Ticker(BRENT_TICKER))
            append_price_row(CSV_PATH, wti, brent)
            print(f"WTI: {wti} | Brent: {brent}")
            time.sleep(60)
    except KeyboardInterrupt:
        print("Tracker stopped.")


if __name__ == "__main__":
    print_headlines()
    track_prices()
