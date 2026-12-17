# Sieve GLOSSARY.md

**Instrument**:
One tradable security, named by its symbol.
_Avoid_: Stock, ticker

**Session**:
One trading day of an instrument's market.
_Avoid_: Day, bar, candle

**Series**:
One instrument's values of one kind (closes, highs, lows or volumes), one per session.
_Avoid_: Timeseries, column

**Window**:
The most recent sessions an indicator reads.
_Avoid_: Lookback, period

**Indicator**:
A number computed from an instrument's series over a window.
_Avoid_: Feature, signal, metric

**Threshold**:
The fixed number a rule compares an indicator's value with.
_Avoid_: Limit, cutoff, level

**Rule**:
A comparison of one indicator's value with a threshold.
_Avoid_: Filter, gate, condition

**Status**:
The outcome of a rule or of several rules together: PASS, FAIL or UNKNOWN.
_Avoid_: Verdict

**Unknown**:
The status when the data cannot answer; never a pass, a fail or zero.
_Avoid_: Missing, N/A

**Ranking**:
The order of instruments by one indicator's value, highest first; those without one stand apart.
_Avoid_: Score, leaderboard

**Setup**:
A trading pattern written as rules, such as a momentum breakout.
_Avoid_: Strategy, screen
