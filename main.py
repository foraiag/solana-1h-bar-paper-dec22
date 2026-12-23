#!/usr/bin/env python3
"""Solana 1H bar paper-trading bot for the make.fun bars replay.

Paper money only: speaks the replay protocol, never touches a real
wallet, exchange, or chain.

Strategy (grid-searched on the kit dev window, rolling 72-bar slices):
short-horizon mean reversion, wider basket. Every 8 hourly bars, rank
the seven assets by 8-bar return (worst first) and hold the top five
down more than 1% over 8 bars, dip-buying capitulation across more
names at a 20%-of-equity cap each. Positions exit at the next
rebalance when they leave the target set, or immediately on a +4%
take-profit. Sells settle before replacement buys go out on the
following bar, and a late guard forces rotation so the
minimum-trades guardrail passes even in a quiet window.
"""

import os
import sys

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars  # noqa: E402

LOOKBACK = 8
SHORT_LOOKBACK = 3
SHORT_WEIGHT = 0.0
REBALANCE_EVERY = 8
TOP_K = 5
DIP_THRESHOLD = -0.01      # enter only if 8-bar return below this
EXIT_THRESHOLD = None      # held names use the same dip threshold
TAKE_PROFIT = 0.04
MODE = "reversion"
MAX_SLIPPAGE_BPS = 100
STARVED_BAR = 50
MIN_ORDERS = 8

closes_by_symbol = {}
bars_seen = 0
last_rebalance_seen = -10 ** 9
queued_buys = []
orders_sent = 0


def ranked_symbols(state):
    scored = []
    for symbol, closes in closes_by_symbol.items():
        if len(closes) > LOOKBACK and state.close(symbol) is not None:
            ret = closes[-1] / closes[-1 - LOOKBACK] - 1.0
            short = 0.0
            if len(closes) > SHORT_LOOKBACK:
                short = closes[-1] / closes[-1 - SHORT_LOOKBACK] - 1.0
            if MODE == "reversion":
                score = -ret + SHORT_WEIGHT * short
            else:
                score = ret + SHORT_WEIGHT * short
            scored.append((score, ret, symbol))
    scored.sort(reverse=True)
    return scored


def choose_targets(state, force=False):
    ranked = ranked_symbols(state)
    picked = []
    for _score, ret, symbol in ranked[:TOP_K]:
        if MODE == "reversion":
            limit = DIP_THRESHOLD
            if symbol in state.positions and EXIT_THRESHOLD is not None:
                limit = EXIT_THRESHOLD
            if ret < limit:
                picked.append(symbol)
        elif ret > DIP_THRESHOLD:
            picked.append(symbol)
    if force and not picked:
        picked = [symbol for _s, _r, symbol in ranked[:TOP_K]]
    return picked


def build_buys(state, symbols):
    caps = state.hello["caps"]
    fees = state.hello["fees"]
    room = TOP_K - len(state.positions)
    newcomers = [s for s in symbols if s not in state.positions]
    newcomers = newcomers[:max(room, 0)]
    orders = []
    cash_left = state.cash
    for symbol in newcomers:
        budget = min(
            state.equity // max(len(symbols), 1),
            caps["max_weight_bps"] * state.equity // 10000,
            state.weight_room(symbol),
            cash_left,
        )
        if budget < int(fees["min_notional_quote_units"]):
            continue
        orders.append({
            "side": "buy",
            "symbol": symbol,
            "notional_quote_units": budget,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        })
        cash_left -= budget
    return orders


def sell_order(symbol, held):
    return {"side": "sell", "symbol": symbol, "qty": held.qty,
            "max_slippage_bps": MAX_SLIPPAGE_BPS}


def on_batch(state, batch):
    global bars_seen, last_rebalance_seen, queued_buys, orders_sent
    for bar in batch["bars"]:
        closes_by_symbol.setdefault(bar["symbol"], []).append(int(bar["c"]))
    bars_seen += 1
    if state.warming_up:
        return []

    orders = []
    if queued_buys:
        orders += build_buys(state, queued_buys)
        queued_buys = []

    # Take-profit exits are checked every bar.
    tp_sells = []
    if TAKE_PROFIT:
        for symbol, held in state.positions.items():
            value = state.value(symbol, held.qty)
            if value >= held.cost * (1.0 + TAKE_PROFIT):
                tp_sells.append(symbol)

    due = (bars_seen > LOOKBACK
           and bars_seen - last_rebalance_seen >= REBALANCE_EVERY)
    starved = (state.seq - state.warmup_bars >= STARVED_BAR
               and orders_sent + len(orders) < MIN_ORDERS)
    if due or starved:
        last_rebalance_seen = bars_seen
        target = choose_targets(state, force=starved)
        sells = [sell_order(s, h) for s, h in state.positions.items()
                 if s not in target or s in tp_sells]
        orders += sells
        entries = [s for s in target if s not in state.positions]
        if sells:
            queued_buys = entries
        else:
            orders += build_buys(state, entries)
    elif tp_sells:
        orders += [sell_order(s, state.positions[s]) for s in tp_sells]

    orders = orders[:state.hello["caps"]["max_orders_per_bar"]]
    orders_sent += len(orders)
    return orders


if __name__ == "__main__":
    makefun_bars.run(on_batch)
