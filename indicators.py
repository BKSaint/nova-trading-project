"""Indicator functions: pure transforms over daily OHLCV bars.

These only transform bars into chartable series, implemented from their
public definitions.

- ``heikin_ashi`` — Heikin Ashi bars.
- ``vwap`` — running (anchored) VWAP over the loaded window. Daily bars have
  no intraday session to reset on, so this is a cumulative VWAP, not a
  per-day session VWAP.
- ``atr_trailing_stop`` — long-side ATR trailing stop (a rising floor under
  price). It is a chart overlay, not a trade signal.
- ``sr_channels`` — rolling support / resistance from window highs and lows.
"""

from __future__ import annotations

import pandas as pd


def heikin_ashi(bars: pd.DataFrame) -> pd.DataFrame:
    """Return Heikin Ashi OHLC for ``bars`` (needs Open/High/Low/Close).

    HA_Close = (O + H + L + C) / 4
    HA_Open  = (prev HA_Open + prev HA_Close) / 2, seeded with (O + C) / 2
    HA_High  = max(H, HA_Open, HA_Close)
    HA_Low   = min(L, HA_Open, HA_Close)
    """
    o, h, l, c = bars["Open"], bars["High"], bars["Low"], bars["Close"]
    ha_close = (o + h + l + c) / 4.0
    ha_open = pd.Series(index=bars.index, dtype=float)
    ha_open.iloc[0] = (o.iloc[0] + c.iloc[0]) / 2.0
    for i in range(1, len(bars)):
        ha_open.iloc[i] = (ha_open.iloc[i - 1] + ha_close.iloc[i - 1]) / 2.0
    ha_open = ha_open.astype(float)
    ha_high = pd.concat([h, ha_open, ha_close], axis=1).max(axis=1)
    ha_low = pd.concat([l, ha_open, ha_close], axis=1).min(axis=1)
    return pd.DataFrame(
        {"Open": ha_open, "High": ha_high, "Low": ha_low, "Close": ha_close},
        index=bars.index,
    )


def vwap(bars: pd.DataFrame) -> pd.Series:
    """Running VWAP: cumulative typical-price x volume / cumulative volume.

    Typical price = (H + L + C) / 3. With daily bars this is anchored to the
    start of the loaded window (there is no intraday session to reset on).
    """
    typical = (bars["High"] + bars["Low"] + bars["Close"]) / 3.0
    cum_pv = (typical * bars["Volume"]).cumsum()
    cum_v = bars["Volume"].cumsum()
    return (cum_pv / cum_v).rename("VWAP")


def _atr(bars: pd.DataFrame, period: int = 14) -> pd.Series:
    """Average True Range with Wilder's smoothing (alpha = 1 / period)."""
    prev_close = bars["Close"].shift(1)
    tr = pd.concat(
        [
            bars["High"] - bars["Low"],
            (bars["High"] - prev_close).abs(),
            (bars["Low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return tr.ewm(alpha=1.0 / period, adjust=False).mean().rename("ATR")


def atr_trailing_stop(
    bars: pd.DataFrame, period: int = 14, multiplier: float = 3.0
) -> pd.Series:
    """Long-side ATR trailing stop: a floor that only ever rises.

    stop_0 = Close_0 - multiplier * ATR_0; thereafter
    stop_t = max(stop_{t-1}, Close_t - multiplier * ATR_t).
    Price can fall through the stop — that is what being stopped out means —
    so the invariant is the ratchet (it never falls), not staying below close.
    It is a chart overlay, not an entry/exit rule.
    """
    atr = _atr(bars, period=period)
    floor = bars["Close"] - multiplier * atr
    stop = floor.copy()
    for i in range(1, len(bars)):
        stop.iloc[i] = max(stop.iloc[i - 1], floor.iloc[i])
    return stop.rename("ATR_Trailing_Stop")


def sr_channels(bars: pd.DataFrame, window: int = 20) -> pd.DataFrame:
    """Support / resistance channels: rolling window low / high.

    Resistance = rolling max of High, Support = rolling min of Low over the
    last ``window`` bars (min_periods=1 so the first bars still get values).
    """
    return pd.DataFrame(
        {
            "Resistance": bars["High"].rolling(window, min_periods=1).max(),
            "Support": bars["Low"].rolling(window, min_periods=1).min(),
        },
        index=bars.index,
    )


def add_indicators(bars: pd.DataFrame) -> pd.DataFrame:
    """Return ``bars`` with the indicator series attached as columns."""
    out = bars.copy()
    ha = heikin_ashi(bars)
    out["HA_Open"], out["HA_High"] = ha["Open"], ha["High"]
    out["HA_Low"], out["HA_Close"] = ha["Low"], ha["Close"]
    out["VWAP"] = vwap(bars)
    out["ATR_Trailing_Stop"] = atr_trailing_stop(bars)
    sr = sr_channels(bars)
    out["Resistance"], out["Support"] = sr["Resistance"], sr["Support"]
    return out


if __name__ == "__main__":
    import sys

    from data import fetch_daily

    ticker = sys.argv[1] if len(sys.argv) > 1 else "AAPL"
    bars = fetch_daily(ticker)
    enriched = add_indicators(bars)
    print(f"{ticker}: {len(bars)} daily bars, {bars.index[0].date()} to {bars.index[-1].date()}")
    print(enriched.tail(3).to_string())
