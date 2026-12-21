"""The verdict on line 1 of a review or a scaffold check report."""
from enum import StrEnum


class Verdict(StrEnum):
    """How line 1 starts."""
    # Good: the line holds nothing else.
    PASS = "pass"
    # Not good: the line goes on with the reason, as in `fail: <why>`.
    FAIL = "fail"
