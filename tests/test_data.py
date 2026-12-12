"""Tests for data.py — run: python -m pytest tests/  (or unittest).

No network needed: the live-fetch path is exercised only by the
fallback test, which uses a nonsense ticker and expects the cached sample.
"""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import data as data_mod


def _sample_frame() -> pd.DataFrame:
    idx = pd.to_datetime(["2026-12-04", "2026-12-05", "2026-12-08"])
    return pd.DataFrame(
        {
            "Open": [100.0, 101.0, 102.0],
            "High": [101.0, 102.0, 103.0],
            "Low": [99.0, 100.0, 101.0],
            "Close": [100.5, 101.5, 102.5],
            "Volume": [1000, 1100, 1200],
        },
        index=idx,
    )


def test_normalise_keeps_required_columns_in_order():
    out = data_mod._normalise(_sample_frame())
    assert list(out.columns) == data_mod.REQUIRED_COLUMNS
    assert len(out) == 3


def test_normalise_rejects_missing_column():
    df = _sample_frame().drop(columns=["Volume"])
    with pytest.raises(ValueError, match="missing columns"):
        data_mod._normalise(df)


def test_load_sample_matches_cached_csv():
    bars = data_mod.load_sample()
    assert list(bars.columns) == data_mod.REQUIRED_COLUMNS
    assert len(bars) >= 20  # at least a few weeks of daily bars
    assert bars.index.is_monotonic_increasing
    assert (bars["High"] >= bars["Low"]).all()


def test_fetch_daily_falls_back_to_sample_when_live_fetch_fails():
    bars = data_mod.fetch_daily("ZZZZINVALID")
    sample = data_mod.load_sample()
    pd.testing.assert_frame_equal(bars, sample)
