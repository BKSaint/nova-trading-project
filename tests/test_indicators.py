"""Tests for indicators.py — pure-function checks on synthetic bars."""

import pandas as pd
import pytest

from indicators import (
    add_indicators,
    atr_trailing_stop,
    heikin_ashi,
    sr_channels,
    vwap,
)


def _bars():
    return pd.DataFrame(
        {
            "Open": [100.0, 102.0, 101.0, 103.0, 105.0],
            "High": [103.0, 104.0, 102.0, 106.0, 107.0],
            "Low": [99.0, 100.0, 99.0, 101.0, 103.0],
            "Close": [102.0, 101.0, 100.0, 105.0, 106.0],
            "Volume": [1000.0, 2000.0, 1500.0, 3000.0, 2500.0],
        },
        index=pd.date_range("2026-12-01", periods=5, freq="D"),
    )


def test_heikin_ashi_close_is_average_of_ohlc():
    ha = heikin_ashi(_bars())
    assert ha["Close"].iloc[0] == pytest.approx((100 + 103 + 99 + 102) / 4)
    assert ha["Close"].iloc[3] == pytest.approx((103 + 106 + 101 + 105) / 4)


def test_heikin_ashi_open_recurses_from_previous_bar():
    ha = heikin_ashi(_bars())
    # Seeded with (Open + Close) / 2 on the first bar.
    assert ha["Open"].iloc[0] == pytest.approx((100 + 102) / 2)
    # Second bar: (prev HA_Open + prev HA_Close) / 2.
    assert ha["Open"].iloc[1] == pytest.approx(
        (ha["Open"].iloc[0] + ha["Close"].iloc[0]) / 2
    )
    assert (ha["High"] >= ha[["Open", "Close"]].max(axis=1)).all()
    assert (ha["Low"] <= ha[["Open", "Close"]].min(axis=1)).all()


def test_vwap_matches_cumulative_typical_price():
    bars = _bars()
    typical = (bars["High"] + bars["Low"] + bars["Close"]) / 3.0
    expected = (typical * bars["Volume"]).cumsum() / bars["Volume"].cumsum()
    pd.testing.assert_series_equal(vwap(bars), expected.rename("VWAP"))


def test_atr_trailing_stop_never_falls_and_starts_below_close():
    bars = _bars()
    stop = atr_trailing_stop(bars, period=2, multiplier=1.0)
    assert (stop.diff().dropna() >= 0).all(), "trailing stop must never fall"
    assert stop.iloc[0] < bars["Close"].iloc[0]
    # Price can fall through a trailing stop (that is what "stopped out"
    # means), so no blanket stop < close assertion — the ratchet is the
    # invariant.


def test_sr_channels_are_rolling_high_low():
    bars = _bars()
    sr = sr_channels(bars, window=3)
    assert sr["Resistance"].iloc[2] == pytest.approx(104.0)  # max High rows 0-2
    assert sr["Support"].iloc[2] == pytest.approx(99.0)  # min Low rows 0-2
    assert (sr["Resistance"] >= sr["Support"]).all()


def test_add_indicators_runs_on_the_real_sample():
    from data import load_sample

    enriched = add_indicators(load_sample())
    assert len(enriched) == 500
    assert enriched["VWAP"].notna().all()
    assert enriched["ATR_Trailing_Stop"].notna().all()
    # Ratchet invariant on real data: the stop never falls.
    assert (enriched["ATR_Trailing_Stop"].diff().dropna() >= 0).all()
    assert enriched["Resistance"].ge(enriched["Support"]).all()
