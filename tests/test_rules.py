import math

import pytest

from sieve.rules import Ranking, Status, check, combine, rank


def test_a_rule_compares_its_value_with_the_threshold() -> None:
    assert check(11.0, ">", 10.0) is Status.PASS
    assert check(9.0, ">", 10.0) is Status.FAIL
    assert check(9.0, "<", 10.0) is Status.PASS
    assert check(10.0, "<=", 10.0) is Status.PASS


def test_a_value_equal_to_the_threshold_at_eight_decimals_is_equal() -> None:
    # 0.1 + 0.2 is 0.30000000000000004 as a float, 0.3 at eight decimals
    assert check(0.1 + 0.2, ">=", 0.3) is Status.PASS
    assert check(0.1 + 0.2, ">", 0.3) is Status.FAIL
    # 0.300000004 is 0.30000000 at eight decimals; 0.30000001 is above the threshold
    assert check(0.300000004, ">", 0.3) is Status.FAIL
    assert check(0.30000001, ">", 0.3) is Status.PASS


def test_an_unknown_value_makes_the_rule_unknown() -> None:
    assert check(None, ">", 0.0) is Status.UNKNOWN


@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf])
def test_a_value_or_threshold_that_is_not_finite_is_refused(bad: float) -> None:
    with pytest.raises(ValueError):
        check(bad, ">", 0.0)
    with pytest.raises(ValueError):
        check(1.0, ">", bad)


def test_an_unknown_operator_is_refused() -> None:
    with pytest.raises(ValueError):
        check(1.0, "==", 0.0)  # type: ignore[arg-type]


def test_any_failing_rule_fails_the_rules_together() -> None:
    assert combine([Status.PASS, Status.UNKNOWN, Status.FAIL]) is Status.FAIL


def test_an_unknown_rule_without_a_failing_one_leaves_them_unknown() -> None:
    assert combine([Status.PASS, Status.UNKNOWN]) is Status.UNKNOWN


def test_rules_that_all_pass_pass_together() -> None:
    assert combine([Status.PASS, Status.PASS]) is Status.PASS


def test_no_rules_are_refused_rather_than_passed() -> None:
    with pytest.raises(ValueError):
        combine([])


def test_a_ranking_puts_the_highest_value_first_and_ties_in_instrument_order() -> None:
    ranking = rank({"MB-E": None, "MB-D": -0.05, "MB-C": 0.30, "MB-B": 0.10, "MB-A": 0.30})
    assert ranking.order == ["MB-A", "MB-C", "MB-B", "MB-D"]
    assert ranking.unknown == ["MB-E"]


def test_a_ranking_compares_values_at_eight_decimals() -> None:
    # 0.123456784 and 0.123456776 are both 0.12345678, so the instrument decides
    assert rank({"MB-Z": 0.123456784, "MB-Y": 0.123456776}).order == ["MB-Y", "MB-Z"]


def test_instruments_without_a_value_stand_apart_in_instrument_order() -> None:
    assert rank({"B": None, "A": None}) == Ranking(order=[], unknown=["A", "B"])


def test_a_ranking_refuses_a_value_that_is_not_finite() -> None:
    with pytest.raises(ValueError):
        rank({"A": math.nan})
