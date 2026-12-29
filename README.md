# Senja Certainty Desk

[![make.fun · predicted-predictions-week-01](https://make.fun/badge/predicted-predictions-week-01.svg)](https://make.fun/bounty/predicted-predictions-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-predictions-week-01)
[![rank](https://make.fun/badge/predicted-predictions-week-01/duwiayuningtiyas572-gif/senja-certainty-desk/rank.svg)](https://make.fun/bounty/predicted-predictions-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-predictions-week-01)
[![reward](https://make.fun/badge/predicted-predictions-week-01/duwiayuningtiyas572-gif/senja-certainty-desk/reward.svg)](https://make.fun/bounty/predicted-predictions-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-predictions-week-01)

Live paper prediction-market bot for the make.fun
**predicted-predictions-week-01** race ($100, 25 paid places, ranked by
annualized MPPM gamma=10), running on predicted.gg as
**Senja Certainty Desk**.

## Strategy

Diversified favorite-carry: buy the near-certain side (0.90–0.985) of
liquid Polymarket contracts, ranked by convergence yield per day,
diversified across themes, at most 24 names and 45% of paper equity.
Sell at 0.995+, cut below 0.80, recycle proceeds into fresh favorites.
Every race order is tagged `mf1.<commit8>.<n>`.

`main.py` is the sandbox entrypoint (copies `PREDICTED.json` to
`/output`, mode 0644). `bot.py` runs live outside the sandbox.
