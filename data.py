"""Data layer: fetch and normalise daily market bars.

Fetches daily bars for one ticker via yfinance (free, public Yahoo Finance
data, no API key), and falls back to the cached ``data/sample.csv`` so the
demo still runs when the live fetch fails or there is no network.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = ["Open", "High", "Low", "Close", "Volume"]
SAMPLE_TICKER = "AAPL"


def _normalise(df: pd.DataFrame) -> pd.DataFrame:
    """Return daily bars with a DatetimeIndex and the required columns."""
    if df is None or df.empty:
        raise ValueError("no rows returned")
    # yfinance can return MultiIndex columns (e.g. ('Close', 'AAPL')).
    if isinstance(df.columns, pd.MultiIndex):
        df = df.copy()
        df.columns = [c[0] for c in df.columns]
    df = df.copy()
    df.index = pd.to_datetime(df.index)
    df = df.sort_index()
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"missing columns: {missing}")
    return df[REQUIRED_COLUMNS]


def fetch_live(ticker: str, period: str = "2y") -> pd.DataFrame:
    """Fetch daily bars for ``ticker`` from Yahoo Finance via yfinance."""
    import yfinance as yf

    df = yf.Ticker(ticker).history(period=period, interval="1d", auto_adjust=False)
    return _normalise(df)


def load_sample(csv_path: str | Path = "data/sample.csv") -> pd.DataFrame:
    """Load the cached sample bars (daily AAPL, see the CSV header)."""
    path = Path(csv_path)
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    return _normalise(df)


def fetch_daily(
    ticker: str,
    period: str = "2y",
    fallback_csv: str | Path = "data/sample.csv",
) -> pd.DataFrame:
    """Fetch daily bars, falling back to the cached sample on any failure.

    Returns the requested ticker's bars when the live fetch works. When it
    does not, logs a warning and returns the cached sample instead, so the
    dashboard still has something to chart. Callers that need to know which
    happened can compare the result against :func:`load_sample`.
    """
    ticker = ticker.strip().upper()
    try:
        bars = fetch_live(ticker, period=period)
        logger.info("live fetch ok: %s, %d daily bars", ticker, len(bars))
        return bars
    except Exception as exc:  # noqa: BLE001 - any fetch failure -> fallback
        logger.warning("live fetch failed for %s (%s); using cached sample", ticker, exc)
    return load_sample(fallback_csv)


if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO)
    ticker = sys.argv[1] if len(sys.argv) > 1 else SAMPLE_TICKER
    bars = fetch_daily(ticker)
    # Say plainly which data this is: the fallback returns the cached AAPL
    # sample, so a different ticker printing sample rows must not be
    # mistaken for that ticker's live bars.
    try:
        source = "cached sample (live fetch failed)" if bars.equals(load_sample()) else "live"
    except Exception:
        source = "live"
    print(f"{ticker}: {len(bars)} daily bars, {bars.index[0].date()} to {bars.index[-1].date()} [{source}]")
    print(bars.tail(3).to_string())
