"""Where every rule and ranking compares: at PLACES decimals, so that one value computed two ways
decides the same way."""

import math
import operator
from collections.abc import Callable, Iterable, Mapping
from enum import StrEnum
from typing import Literal, NamedTuple

PLACES = 8

type Operator = Literal[">", ">=", "<", "<="]

_COMPARE: dict[str, Callable[[float, float], bool]] = {
    ">": operator.gt,
    ">=": operator.ge,
    "<": operator.lt,
    "<=": operator.le,
}


class Status(StrEnum):
    PASS = "PASS"
    FAIL = "FAIL"
    UNKNOWN = "UNKNOWN"


def check(value: float | None, op: Operator, threshold: float) -> Status:
    """The status of the rule `value op threshold`, both sides rounded to PLACES decimals; an
    unknown value (None) leaves the rule UNKNOWN."""
    compare = _COMPARE.get(op)
    if compare is None:
        raise ValueError(f"unknown operator {op!r}")
    _finite(threshold)
    if value is None:
        return Status.UNKNOWN
    _finite(value)
    return Status.PASS if compare(round(value, PLACES), round(threshold, PLACES)) else Status.FAIL


def combine(statuses: Iterable[Status]) -> Status:
    """Rules taken together: FAIL if any fails, else UNKNOWN if any is unknown, else PASS. No rules
    at all are refused rather than passed."""
    seen = set(statuses)
    if not seen:
        raise ValueError("no statuses to combine")
    if Status.FAIL in seen:
        return Status.FAIL
    if Status.UNKNOWN in seen:
        return Status.UNKNOWN
    return Status.PASS


class Ranking(NamedTuple):
    order: list[str]
    """Instruments with a value, the highest first."""
    unknown: list[str]
    """Instruments without one, in instrument order."""


def rank(values: Mapping[str, float | None]) -> Ranking:
    """Instruments by value, the highest first at PLACES decimals, a tie in instrument order; an
    instrument whose value is unknown (None) stands apart, never ranked."""
    known: dict[str, float] = {}
    for instrument, value in values.items():
        if value is not None:
            _finite(value)
            known[instrument] = round(value, PLACES)
    return Ranking(
        order=sorted(known, key=lambda instrument: (-known[instrument], instrument)),
        unknown=sorted(instrument for instrument, value in values.items() if value is None),
    )


def _finite(value: float) -> None:
    if not math.isfinite(value):
        raise ValueError(f"{value} is not a finite number")
