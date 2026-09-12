"""Binance kline streaming that persists completed candles in Market Lab DBs."""
from __future__ import annotations

import json
from websocket import WebSocketApp

from database import MarketLabDataBase


def save_kline(active_database: MarketLabDataBase, candle: dict) -> bool:
    """Store a completed Binance kline, returning whether it was persisted.

    ``INSERT OR IGNORE`` in :meth:`MarketLabDataBase.insert_download_data`
    makes duplicate websocket messages safe to process.
    """
    if not candle.get("x", False):
        return False
    open_time = int(candle["t"])
    values = [
        open_time, float(candle["o"]), float(candle["h"]), float(candle["l"]),
        float(candle["c"]), float(candle["v"]), int(candle["T"]),
        float(candle["q"]), int(candle["n"]), float(candle["V"]), float(candle["Q"]),
    ]
    active_database.insert_download_data(values, open_time)
    active_database.database_commit()
    return True


def stream_live_candles(active_database: MarketLabDataBase, *, symbol: str | None = None,
                        interval: str | None = None, run_forever: bool = True):
    """Create a websocket client bound to a Market Lab database.

    The client is returned when ``run_forever`` is false, which also makes the
    callback straightforward to exercise in tests or embed in a GUI.
    """
    symbol = (symbol or active_database.get_symbol()).lower()
    interval = interval or active_database.get_timeframe()
    url = f"wss://stream.binance.com:9443/ws/{symbol}@kline_{interval}"

    def on_message(_ws, message):
        data = json.loads(message)
        if data.get("e") == "kline":
            save_kline(active_database, data["k"])

    ws = WebSocketApp(url, on_message=on_message)
    if run_forever:
        ws.run_forever()
    return ws


if __name__ == "__main__":
    raise SystemExit("Open a Market Lab database and call stream_live_candles(database).")
