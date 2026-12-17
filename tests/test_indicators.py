import math

import pytest

from sieve.indicators import (
    accumulation_ratio,
    adr,
    atr,
    base_width,
    ema,
    higher_low_margin,
    largest_rise,
    median_dollar_volume,
    period_return,
    sma,
    sma_change,
)
from sieve.rules import Status, check, combine

# Six sessions, oldest first: the hand-computed table of the engine sieve grew out of
HIGHS = [10.5, 11.0, 11.2, 10.9, 12.0, 12.3]
LOWS = [9.5, 9.8, 10.4, 10.1, 10.5, 11.6]
CLOSES = [10.0, 10.8, 10.6, 10.6, 11.9, 12.0]
VOLUMES = [1000.0, 1200.0, 900.0, 1100.0, 2000.0, 800.0]


def near(expected: float) -> object:
    """Equal within 1e-9, finer than the eight decimals rules compare at."""
    return pytest.approx(expected, abs=1e-9)


def test_sma_is_the_mean_of_its_window() -> None:
    # (10.6 + 11.9 + 12.0) / 3
    assert sma(CLOSES, 3) == near(11.5)


def test_an_indicator_without_enough_sessions_is_unknown() -> None:
    assert sma(CLOSES, 7) is None


@pytest.mark.parametrize("bad", [math.nan, math.inf, None])
def test_a_window_holding_something_other_than_a_finite_number_is_refused(
    bad: float | None,
) -> None:
    with pytest.raises(ValueError):
        sma([1.0, 2.0, bad], 2)  # type: ignore[list-item]


def test_a_window_below_one_session_is_refused() -> None:
    with pytest.raises(ValueError):
        sma(CLOSES, 0)


def test_ema_is_seeded_by_the_mean_of_the_first_n_of_its_last_5n_values() -> None:
    # EMA3 over 10, 11, 12 and twelve 12s: the seed is 11 and each step halves the distance to
    # 12, so after twelve steps it is 12 - 2**-12
    values = [10.0, 11.0, 12.0] + [12.0] * 12
    assert ema(values, 3) == 11.999755859375
    # a value before the last 5n counts for nothing
    assert ema([1000.0, *values], 3) == 11.999755859375
    # a straight line keeps the lag (n - 1) / 2: EMA50 over 100..349 is 349 - 24.5
    assert ema([100.0 + i for i in range(250)], 50) == near(324.5)


def test_ema_needs_5n_values() -> None:
    assert ema([12.0] * 14, 3) is None


def test_atr_is_the_mean_true_range_of_its_window() -> None:
    # true ranges of sessions 1..5 against the close before each: 1.2, 0.8, 0.8, 1.5, 0.7
    assert atr(HIGHS, LOWS, CLOSES, 5) == near(1.0)
    assert atr(HIGHS, LOWS, CLOSES, 2) == near(1.1)
    assert atr(HIGHS, LOWS, CLOSES, 1) == near(0.7)


def test_atr_needs_the_close_before_its_window() -> None:
    assert atr(HIGHS, LOWS, CLOSES, 6) is None


def test_series_of_unequal_length_are_refused() -> None:
    with pytest.raises(ValueError):
        atr(HIGHS, LOWS[:-1], CLOSES, 2)


def test_adr_is_the_mean_of_high_over_low_minus_one() -> None:
    # 98.5 / 95.5 - 1 = 3 / 95.5 = 0.03141361256...
    assert adr([98.5] * 20, [95.5] * 20, 20) == near(0.0314136126)
    # ten sessions at 1.04 and ten at 1.06 average to 0.05
    assert adr([104.0] * 10 + [106.0] * 10, [100.0] * 20, 20) == near(0.05)


def test_adr_with_a_zero_low_in_its_window_is_unknown() -> None:
    assert adr([1.0, 1.0], [0.5, 0.0], 2) is None


def test_period_return_is_the_last_close_over_the_close_n_sessions_before_minus_one() -> None:
    assert period_return(CLOSES, 5) == near(0.2)  # 12.0 / 10.0 - 1
    assert period_return(CLOSES, 1) == near(0.0084033613)  # 12.0 / 11.9 - 1


def test_period_return_needs_n_plus_one_sessions_and_a_close_above_zero_to_start() -> None:
    assert period_return(CLOSES, 6) is None
    assert period_return([0.0, 5.0], 1) is None


def test_too_few_sessions_leave_a_rule_unknown_and_a_failing_rule_decides() -> None:
    # The glossary's example: 40 sessions cannot give SMA(50), so that rule is UNKNOWN; a flat
    # series also fails a rule asking a 20-session return above 0.30, so together they FAIL
    closes = [10.0] * 40
    trend = check(sma(closes, 50), "<", closes[-1])
    move = check(period_return(closes, 20), ">", 0.30)
    assert trend is Status.UNKNOWN
    assert move is Status.FAIL
    assert combine([trend, move]) is Status.FAIL


def test_median_dollar_volume_is_the_median_close_times_volume_of_its_window() -> None:
    # close times volume: 10000, 12960, 9540, 11660, 23800, 9600
    assert median_dollar_volume(CLOSES, VOLUMES, 6) == near(10830.0)  # (10000 + 11660) / 2
    assert median_dollar_volume(CLOSES, VOLUMES, 3) == near(11660.0)  # of 11660, 23800, 9600


def test_base_width_is_the_range_of_its_window_over_the_last_close() -> None:
    assert base_width(HIGHS, LOWS, CLOSES, 6) == near(0.2333333333)  # (12.3 - 9.5) / 12.0


def test_base_width_over_a_zero_close_is_unknown() -> None:
    assert base_width([1.0], [0.5], [0.0], 1) is None


def test_accumulation_ratio_weighs_up_sessions_against_down_sessions_by_dollar_volume() -> None:
    # against the close before: up 12960, down 9540, level (left out), up 23800, up 9600, so
    # U = 46360, D = 9540 and U / (U + D) = 46360 / 55900
    assert accumulation_ratio(CLOSES, VOLUMES, 5) == near(0.8293381038)


def test_accumulation_ratio_with_only_level_sessions_is_unknown() -> None:
    assert accumulation_ratio([10.0] * 4, [100.0] * 4, 3) is None


def test_largest_rise_pairs_each_high_with_the_lowest_low_before_it() -> None:
    # (H, L): (20, 19), (12, 10), (13, 11), (15, 12) give 15 / 10 - 1; the high of 20 comes
    # before the low of 10, so 20 / 10 - 1 does not count
    assert largest_rise([20.0, 12.0, 13.0, 15.0], [19.0, 10.0, 11.0, 12.0], 4) == near(0.5)
    # every high below every earlier low: the smallest fall, 27 / 28 - 1 = -1/28
    assert largest_rise([30.0, 27.0, 24.0], [28.0, 25.0, 22.0], 3) == near(-0.0357142857)
    # the last session's low divides nothing: (2, 1), (3, 0) give 3 / 1 - 1
    assert largest_rise([2.0, 3.0], [1.0, 0.0], 2) == near(2.0)


def test_largest_rise_dividing_by_a_zero_low_is_unknown() -> None:
    assert largest_rise([1.0, 2.0], [0.0, 1.0], 2) is None


def test_largest_rise_needs_two_sessions() -> None:
    assert largest_rise([10.0], [9.0], 2) is None
    with pytest.raises(ValueError):
        largest_rise([10.0, 11.0], [9.0, 10.0], 1)


def test_sma_change_is_the_average_now_minus_the_average_lag_sessions_before() -> None:
    assert sma_change([10.0, 11.0, 12.0, 13.0], 3, 1) == near(1.0)  # 12 - 11
    # (12 + 15 + 13) / 3 - (10 + 14 + 12) / 3; over the last four with a lag of one,
    # (12 + 15 + 13) / 3 - (14 + 12 + 15) / 3
    assert sma_change([10.0, 14.0, 12.0, 15.0, 13.0], 3, 2) == near(1.3333333333)
    assert sma_change([14.0, 12.0, 15.0, 13.0], 3, 1) == near(-0.3333333333)


def test_a_rising_average_rule_reads_the_change_at_eight_decimals() -> None:
    # (10 + 10 + 10.00000001) / 3 - 10 = 0.0000000033..., which is 0 at eight decimals
    change = sma_change([10.0, 10.0, 10.0, 10.00000001], 3, 1)
    assert check(change, ">", 0.0) is Status.FAIL


def test_sma_change_needs_n_plus_lag_values_and_a_lag_of_at_least_one() -> None:
    assert sma_change([10.0, 11.0, 12.0], 3, 1) is None
    with pytest.raises(ValueError):
        sma_change([10.0, 11.0, 12.0, 13.0], 3, 0)


def test_higher_low_margin_is_the_smallest_rise_between_the_lowest_lows_of_equal_parts() -> None:
    # lows 10, 11 | 12, 11.5 | 13, 12: part lows 10, 11.5, 12 rise by 1.5, then 0.5
    assert higher_low_margin([10.0, 11.0, 12.0, 11.5, 13.0, 12.0], 6, 3) == near(0.5)
    # 10, 11 | 9.5, 12 | 13, 12: part lows 10, 9.5, 12
    assert higher_low_margin([10.0, 11.0, 9.5, 12.0, 13.0, 12.0], 6, 3) == near(-0.5)
    # 10, 11 | 10, 12 | 13, 12: equal part lows give 0, which no "higher" rule passes
    assert higher_low_margin([10.0, 11.0, 10.0, 12.0, 13.0, 12.0], 6, 3) == near(0.0)


def test_higher_low_margin_needs_its_window_cut_into_at_least_two_equal_parts() -> None:
    lows = [10.0, 11.0, 12.0, 11.5, 13.0, 12.0]
    assert higher_low_margin(lows[:4], 6, 3) is None
    for n, parts in ((6, 4), (6, 1), (0, 2)):
        with pytest.raises(ValueError):
            higher_low_margin(lows, n, parts)
