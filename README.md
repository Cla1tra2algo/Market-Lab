# Market Lab

Market Lab is a CLI python app runnable in a terminal for exploring data from BINANCE crypto markets (USDT). It stores downloaded data in a SQLite database history of any -USDT symbol available on BINANCE. It also calculates indicators, events and statistics locally, can plot series, mark events on the graph, and plot classic statistic chart or heatmap.

## What it does

- Opens a SQLite database for a Binance `USDT` market and timeframe.
- Downloads and uptade historical data from BINANCE rest API`
- Calculates and stores in the SQLite table `candles` native or user-defined indicators.
- Calculates and stores in SQLite table `status` events.
- Plots series and positive and negative event markers.
- Produces one- (classic chart) or two-variable (heatmap) quantile statistics.

The nztivr indicator catalogue includes moving averages, VWEMA, correlation, ATR, relative changes, returns, RSI, Bollinger bands, Savitzky-Golay filtering, and other formulas. The event catalogue includes crossings, extrema, over/under comparisons, and peak detection (full list [here](indicators_and_event_list.md)).

## Requirements

- Python 3.11 or over
- Internet access to Binance for downloads and updates
- A desktop environment capable of displaying Matplotlib windows

Runtime dependencies are declared in `pyproject.toml`: `matplotlib`, `numpy`, `questionary`, `requests`, `rich`, `scipy`, and `websocket-client`.

## How to install and run

You can install Market Lab directly with pip (in a terminal if you have python):

```bash
python -m pip install the-marketlab-project
```

Then open a Python terminal and run:

```python
from market_lab import main
main()
```

Or clone the github repo:

```bash
https://github.com/Cla1tra2algo/Market-Lab.git
````

Then lunch this file:

````run_marketlab.py```

This is the supported way to launch the packaged application after installation.

### First steps: 

At launch, choose **Create a database** or **Open a database**. When creating one, enter a base symbol such as `BTC` (Market Lab appends `USDT`) and choose a supported Binance timeframe. Then use the main menu:

The very first thing you will do after creating a new database, is downloading data with **Download Data** in the main menu. 


1. **Download Data** — download all the symbol history or choose a price range of dates.
2. **Calculate Indicators** — choose a formula, the serie it will be calcuated on, potential argumentl and window.
3. **Calculate Events** — choose a rule and the series it should inspect.
4. **Plot** - choose any serie to plot and any event.
6. **Calculate Statistics** — choose the type (classic chart or heatmap), the event and the serie-s.
5. **Update Data** — download newer candles and attempt to extend saved calculations.

## Data model

Each database (only one database per symbol and timeframe) has these tables:

| Table | Purpose |
| --- | --- |
| `candles` | Binance candles OHLCV and calculated indicators, keyed by `open_time`. |
| `status` | Event-status columns, keyed by `open_time`. Positive and negative values are used by plots and statistics. |
| `indicators_metadata` | Formula name, parameters, window, arguments, hash for each indicator, keyed on `idicator_name`. |
| `events_metadata` | Equivalent metadata for each event. |
| `database_metadata` | Symbol, timeframe, and registered custom-module information. |

The downloaded candle fields on BINANCE are `open_time`, `open`, `high`, `low`, `close`, `volume`, `close_time`, `quote_asset_vol`, `number_of_trades`, `taker_buy_base_asset_volume`, and `taker_buy_quote_asset_volume`.

Indicators values are calcutated on the last candle of the window, the others row are left empty. Trying to calculate a indicator with an name already used will ask to remplace the calculated rows or remplace the name of the indicator you are trying to calculate, so choose clear an specific name.

## Custom indicators and events

Market Lab can import Python modules that define `indicator_dict` and/or `event_dict`. Custom Python is executed during import, so only load code you have reviewed and trust.

Use **Settings → Manage Custom Indicators and Events → Create custom_indicators.py** to generate a starter module, edit it, then use **Register custom module** to validate, register, and load it. The complete, code-aligned extension contract and working examples are in [How to create your own indicators and events](how_to_create_your_own_indicators_and_events.md).

## Project layout

| File | Role |
| --- | --- |
| `run_marketlab.py` | Recommended local launcher for opening the app. |
| `desktop.py` | Interactive terminal user interface and main application entry point. |
| `commands.py` | Menu workflows for download, calculations, plotting, statistics, and custom-module management. |
| `database.py` | SQLite schema, metadata, and data-access helpers. |
| `data_extraction_service.py` | Binance candle downloader. |
| `math_formula.py` | Built-in indicator functions and their registry. |
| `event.py` | Built-in event functions and their registry. |
| `indicators_service.py` / `events_service.py` | Rolling-window calculation engines. |
| `custom_indicators.py` | Example custom module. |
| `math_formula.py`| Registery of native indicators formulas. |
| `event.py`| Registery of native event formulas.|
| `validations_of_user_entry.py`|Validations of user inputs.|
|`display.py`| Manage display for centralised display control.|
|`_service.py` files | Manage back ground labour of MarketLab for the feature indicated.|






## Notes and limitations

- Because the market data come from BINANCE, availability, symbols, and historical coverage are controlled by Binance.
- The application is interactive rather than a stable programmatic API.
- SQLite files and generated custom modules are created next to the project files. Back up databases before replacing columns or registering untrusted changes.
- This project is for analysis, not a recommendation to buy or sell any asset.

## Verification

The repository includes a beta test file for custom-modules:

```bash
python test_smoke.py
```
