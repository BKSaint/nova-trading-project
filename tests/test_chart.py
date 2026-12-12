"""Tests for chart.py — figure structure only, no network."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chart import build_figure, write_dashboard  # noqa: E402
from data import load_sample  # noqa: E402

SAMPLE = Path(__file__).resolve().parent.parent / "data" / "sample.csv"


def test_figure_has_candles_and_four_overlays():
    fig = build_figure(load_sample(SAMPLE), "AAPL", "cached AAPL sample")
    names = [trace.name for trace in fig.data]
    assert names[0] == "AAPL Heikin Ashi"
    assert names[1:] == [
        "VWAP (anchored)",
        "ATR trailing stop",
        "Resistance (20-bar)",
        "Support (20-bar)",
    ]
    assert fig.data[0].type == "candlestick"
    assert all(trace.type == "scatter" for trace in fig.data[1:])


def test_write_dashboard_creates_standalone_html(tmp_path):
    out = write_dashboard(
        load_sample(SAMPLE), "AAPL", "cached AAPL sample", tmp_path / "d.html"
    )
    html = out.read_text()
    assert "AAPL" in html and "Heikin Ashi" in html
    assert len(html) > 10_000  # real chart payload, not an empty page
