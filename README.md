# Market Dashboard

A small Python dashboard that charts daily market data with Heikin Ashi
candles, VWAP, an ATR trailing stop, and support/resistance channels.

It is a charting and data-handling project, not a trading system: no
entry/exit logic, no backtesting, no broker connection, and no financial
advice. It uses public/free data only.

![Market dashboard chart](dashboard.svg)

## Features

- **Heikin Ashi candles** computed from daily OHLC bars
- **Anchored VWAP** over the loaded window
- **ATR trailing stop** overlay (a floor that only ratchets up)
- **Support/resistance channels** from rolling 20-bar highs and lows
- **Toggleable overlays** — click a legend entry to show or hide it
- **Offline demo mode** using a cached sample dataset, so it runs with no
  network and no API key
- **Honest data labeling** — the chart title says whether the data is live
  or the cached sample, so a fallback is never mistaken for live data

## Quick start

```bash
pip install -r requirements.txt
python chart.py --sample     # offline demo -> dashboard.html
```

Then open `dashboard.html` in a browser.

For live data (free Yahoo Finance data via yfinance, no key needed):

```bash
python chart.py AAPL
python chart.py MSFT
```

If the live fetch fails, the dashboard falls back to the cached AAPL sample
and labels it as such.

## Project structure

```
data.py            Fetch and normalise daily bars (yfinance + sample fallback)
indicators.py      Heikin Ashi, VWAP, ATR trailing stop, support/resistance
chart.py           Build the standalone HTML chart (Plotly)
data/sample.csv    Cached daily AAPL bars for the offline demo
tests/             Unit tests for the data layer, indicators, and chart
```

## Tests

```bash
python -m pytest tests/ -q
```

12 tests cover column normalisation, missing-column rejection, sample
fallback, Heikin Ashi math, the VWAP formula, the ATR-stop ratchet
invariant, support/resistance channels, and chart output.

## Tech

Python, pandas, Plotly, yfinance, pytest.

## Notes

- With daily bars there is no intraday session to reset on, so the VWAP
  shown is anchored to the start of the loaded window rather than a
  per-day session VWAP.
- The ATR trailing stop is a chart overlay, not a trade signal.
