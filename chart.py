"""Chart page: one self-contained HTML chart.

Heikin Ashi candles with VWAP, ATR trailing stop, and support/resistance
channels as toggleable overlays (click a legend entry to show/hide it).

Usage:
    python chart.py              # AAPL, live fetch with sample fallback
    python chart.py MSFT
    python chart.py --sample     # cached AAPL sample only (works offline)
Writes dashboard.html next to this file and prints the path.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

from indicators import add_indicators

OVERLAYS = [
    ("VWAP", "VWAP (anchored)", "#f59e0b"),
    ("ATR_Trailing_Stop", "ATR trailing stop", "#ef4444"),
    ("Resistance", "Resistance (20-bar)", "#38bdf8"),
    ("Support", "Support (20-bar)", "#a78bfa"),
]


def build_figure(bars: pd.DataFrame, ticker: str, source: str) -> go.Figure:
    """Heikin Ashi candlesticks + indicator overlays for daily ``bars``."""
    enriched = add_indicators(bars)
    fig = go.Figure()
    fig.add_trace(
        go.Candlestick(
            x=enriched.index,
            open=enriched["HA_Open"],
            high=enriched["HA_High"],
            low=enriched["HA_Low"],
            close=enriched["HA_Close"],
            name=f"{ticker} Heikin Ashi",
            increasing_line_color="#22c55e",
            decreasing_line_color="#f43f5e",
        )
    )
    for column, label, color in OVERLAYS:
        fig.add_trace(
            go.Scatter(
                x=enriched.index,
                y=enriched[column],
                mode="lines",
                name=label,
                line={"color": color, "width": 1.4},
            )
        )
    fig.update_layout(
        title=(
            f"{ticker} — daily Heikin Ashi, VWAP, ATR trailing stop, "
            f"support/resistance [{source}]"
        ),
        xaxis_title="Date",
        yaxis_title="Price (USD)",
        xaxis_rangeslider_visible=False,
        template="plotly_dark",
        legend={"orientation": "h", "y": -0.12},
        margin={"l": 50, "r": 30, "t": 60, "b": 60},
    )
    return fig


def write_dashboard(
    bars: pd.DataFrame,
    ticker: str,
    source: str,
    out_path: str | Path = "dashboard.html",
) -> Path:
    """Write the chart as one standalone HTML file; return its path."""
    fig = build_figure(bars, ticker, source)
    out = Path(out_path)
    fig.write_html(out, include_plotlyjs="cdn", full_html=True)
    return out


if __name__ == "__main__":
    import sys

    from data import SAMPLE_TICKER, fetch_daily, load_sample

    args = [a for a in sys.argv[1:] if a != "--sample"]
    use_sample = "--sample" in sys.argv[1:]
    ticker = (args[0] if args else SAMPLE_TICKER).upper()
    if use_sample:
        bars, source, ticker = load_sample(), "cached AAPL sample", SAMPLE_TICKER
    else:
        bars = fetch_daily(ticker)
        source = (
            "cached AAPL sample (live fetch failed)"
            if bars.equals(load_sample())
            else "live"
        )
        if "cached" in source:
            ticker = SAMPLE_TICKER
    here = Path(__file__).resolve().parent
    out = write_dashboard(bars, ticker, source, here / "dashboard.html")
    print(f"{ticker}: {len(bars)} daily bars [{source}] -> {out}")
