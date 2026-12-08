"""Deliberate failing test - required by the hackathon PDF (CI section).

"Include evidence of a successful CI run and, where possible, a
deliberately failing test."

This test is intentionally wrong (1 + 1 == 3) and marked xfail(strict=True),
so the suite stays green but CI visibly reports it as xfailed. If anyone
"fixes" the assertion to make it pass, strict xfail makes the suite fail -
that is the proof CI catches a changed expectation. Do not delete this file
to hide a real failure.
"""
import pytest


@pytest.mark.xfail(reason="Deliberate failing test - proves CI catches a wrong expectation.", strict=True)
def test_deliberate_failure_example():
    assert 1 + 1 == 3
