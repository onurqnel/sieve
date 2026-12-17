"""Indicators: numbers computed from an instrument's series over a window.

A series is a list of floats, one per session, oldest first. An indicator reads the most recent
sessions it needs and is unknown (None) when there are fewer or a division by zero would decide
it. It never judges its number; that is a rule's work, in `sieve.rules`. A wrong call raises
ValueError: a window or parameter out of range, series of unequal length, or a value in the
window that is not a finite number.
"""

import math
from collections.abc import Sequence
from itertools import accumulate, pairwise
from statistics import fmean, median


def sma(values: Sequence[float], n: int) -> float | None:
    """Simple moving average: the mean of the last `n` values."""
    windows = _window(_at_least("n", n, 1), values)
    if windows is None:
        return None
    (window,) = windows
    return fmean(window)


def ema(values: Sequence[float], n: int) -> float | None:
    """Exponential moving average over the last `5n` values: the mean of the first `n` of them
    seeds it, and each later value `v` steps it as `e = (2v + (n - 1)e) / (n + 1)`."""
    windows = _window(5 * _at_least("n", n, 1), values)
    if windows is None:
        return None
    (window,) = windows
    average = fmean(window[:n])
    for value in window[n:]:
        average = (2 * value + (n - 1) * average) / (n + 1)
    return average


def atr(
    highs: Sequence[float], lows: Sequence[float], closes: Sequence[float], n: int
) -> float | None:
    """Average true range: the mean of the last `n` true ranges, each
    `max(H - L, |H - C_before|, |L - C_before|)`, so `n + 1` sessions are needed."""
    windows = _window(_at_least("n", n, 1) + 1, highs, lows, closes)
    if windows is None:
        return None
    high, low, close = windows
    return fmean(
        max(top - bottom, abs(top - before), abs(bottom - before))
        for top, bottom, before in zip(high[1:], low[1:], close[:-1], strict=True)
    )


def adr(highs: Sequence[float], lows: Sequence[float], n: int) -> float | None:
    """Average daily range: the mean of `H / L - 1` over the last `n` sessions, a fraction; a zero
    low in the window leaves it unknown."""
    windows = _window(_at_least("n", n, 1), highs, lows)
    if windows is None:
        return None
    high, low = windows
    if any(bottom == 0 for bottom in low):
        return None
    return fmean(top / bottom - 1 for top, bottom in zip(high, low, strict=True))


def period_return(closes: Sequence[float], n: int) -> float | None:
    """`C / C_n - 1`: the last close over the close `n` sessions before it, minus one; from a zero
    close it is unknown. Whether dividends count depends on the closes given."""
    windows = _window(_at_least("n", n, 1) + 1, closes)
    if windows is None:
        return None
    (window,) = windows
    if window[0] == 0:
        return None
    return window[-1] / window[0] - 1


def median_dollar_volume(closes: Sequence[float], volumes: Sequence[float], n: int) -> float | None:
    """The median of close times volume over the last `n` sessions."""
    windows = _window(_at_least("n", n, 1), closes, volumes)
    if windows is None:
        return None
    close, volume = windows
    return median(price * size for price, size in zip(close, volume, strict=True))


def base_width(
    highs: Sequence[float], lows: Sequence[float], closes: Sequence[float], n: int
) -> float | None:
    """`(max H - min L) / C`: the range of the last `n` sessions over the last close; a zero close
    leaves it unknown."""
    windows = _window(_at_least("n", n, 1), highs, lows, closes)
    if windows is None:
        return None
    high, low, close = windows
    if close[-1] == 0:
        return None
    return (max(high) - min(low)) / close[-1]


def accumulation_ratio(closes: Sequence[float], volumes: Sequence[float], n: int) -> float | None:
    """`U / (U + D)` over the last `n` sessions: `U` sums close times volume of the sessions that
    closed above the close before them, `D` of those that closed below it. A level session counts
    for neither; with neither kind it is unknown."""
    windows = _window(_at_least("n", n, 1) + 1, closes, volumes)
    if windows is None:
        return None
    close, volume = windows
    up = down = 0.0
    for before, price, size in zip(close[:-1], close[1:], volume[1:], strict=True):
        if price > before:
            up += price * size
        elif price < before:
            down += price * size
    if up + down == 0:
        return None
    return up / (up + down)


def largest_rise(highs: Sequence[float], lows: Sequence[float], n: int) -> float | None:
    """The largest `H_j / L_i - 1` over the last `n` sessions, the low's session `i` before the
    high's `j`; a zero low that a rise divides by leaves it unknown."""
    windows = _window(_at_least("n", n, 2), highs, lows)
    if windows is None:
        return None
    high, low = windows
    if any(bottom == 0 for bottom in low[:-1]):
        return None
    # each high rises most from the lowest low before it
    floors = accumulate(low[:-1], min)
    return max(top / floor - 1 for top, floor in zip(high[1:], floors, strict=True))


def sma_change(values: Sequence[float], n: int, lag: int) -> float | None:
    """`SMA_n` now minus `SMA_n` `lag` sessions before, from the last `n + lag` values; a rising
    average is a change above 0."""
    windows = _window(_at_least("n", n, 1) + _at_least("lag", lag, 1), values)
    if windows is None:
        return None
    (window,) = windows
    return fmean(window[lag:]) - fmean(window[:n])


def higher_low_margin(lows: Sequence[float], n: int, parts: int) -> float | None:
    """The last `n` lows cut into `parts` equal parts, oldest first: the smallest rise from one
    part's lowest low to the next part's. Higher lows are a margin above 0."""
    _at_least("n", n, 1)
    _at_least("parts", parts, 2)
    if n % parts:
        raise ValueError(f"{n} sessions do not cut into {parts} equal parts")
    windows = _window(n, lows)
    if windows is None:
        return None
    (window,) = windows
    size = n // parts
    bottoms = [min(window[start : start + size]) for start in range(0, n, size)]
    return min(later - earlier for earlier, later in pairwise(bottoms))


def _at_least(name: str, value: int, minimum: int) -> int:
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}, got {value}")
    return value


def _window(size: int, *series: Sequence[float]) -> list[Sequence[float]] | None:
    """The last `size` values of each series, or None when the series are shorter."""
    if len({len(values) for values in series}) > 1:
        raise ValueError("the series of one instrument must have equal lengths")
    if len(series[0]) < size:
        return None
    windows = [values[-size:] for values in series]
    for window in windows:
        for value in window:
            if not isinstance(value, int | float) or not math.isfinite(value):
                raise ValueError(f"{value!r} in the window is not a finite number")
    return windows
