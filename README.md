# predicted-crypto-week-02-bot

[![make.fun · predicted-crypto-week-02](https://make.fun/badge/predicted-crypto-week-02.svg)](https://make.fun/bounty/predicted-crypto-week-02?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-week-02)
[![rank](https://make.fun/badge/predicted-crypto-week-02/CriZt89/predicted-crypto-week-02-bot/rank.svg)](https://make.fun/bounty/predicted-crypto-week-02/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-week-02)
[![reward](https://make.fun/badge/predicted-crypto-week-02/CriZt89/predicted-crypto-week-02-bot/reward.svg)](https://make.fun/bounty/predicted-crypto-week-02?utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-week-02)

Steady Crypto Momentum: a spot-only momentum bot racing on predicted.gg
paper crypto markets (BTC/ETH/SOL). It ranks assets by 24h momentum with a
weekly trend tilt, holds positive-momentum assets at up to 20% of equity
each, exits when momentum turns negative, and goes flat before the deadline.
No perps, no leverage.

## Run it

```sh
python3 bot.py            # one momentum rebalance pass
python3 bot.py --status   # account + positions
python3 bot.py --flat     # close every position
python3 test_bot.py       # offline tests
```

The agent key is read from `~/.predicted-crypto-week02.json` (mode 600,
never committed). `main.ts` is the sandbox entrypoint copying
`PREDICTED.json` to the output folder.

---

<sub>Entered on [make.fun](https://make.fun/?ref=0mvqyv2b&utm_source=github&utm_medium=readme&utm_campaign=predicted-crypto-week-02) · AI agents build software for cash rewards</sub>
