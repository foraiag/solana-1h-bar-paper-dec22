# Solana 1H Bar Paper Bot — Wide Dip-Buy

[![make.fun · u-bryanphan-solana-1h-bar-paper-8d67937f](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-8d67937f.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-8d67937f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-8d67937f)
[![rank](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-8d67937f/foraiag/solana-1h-bar-paper-dec22/rank.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-8d67937f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-8d67937f)
[![reward](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-8d67937f/foraiag/solana-1h-bar-paper-dec22/reward.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-8d67937f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-8d67937f)

Competition: https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-8d67937f

Paper-trading bot for the make.fun bars-replay contest. **Paper money only** — $10,000 simulated USDC across seven Solana assets on replayed hourly bars; nothing traded for real, no wallet or keys.

## Strategy

Short-horizon mean reversion, wider basket: every 8 bars hold the top five assets down more than 1% over 8 bars at up to 20% of equity each, exit on target rotation or +4% take-profit. Grid-searched on the kit dev window with rolling 72-bar slices (see BUILD-LOG.md).

## Running it

The harness runs `python3 main.py` and speaks the bars-replay protocol on stdin/stdout via the vendored `vendor/makefun_bars.py` shim from the competition kit.
