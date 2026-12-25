"""Shared by all tests.

The full suite takes several minutes. To run it in parts at the same time, set CLAW_TEST_PART to
"1/4", "2/4", "3/4" and "4/4" in four terminals.
"""

import os

import pytest
from clawkit import known


@pytest.fixture(autouse=True)
def nothing_known_from_the_last_test():
    """A new scene starts with this too. Without it, a test could pass or fail because of the one before."""
    known.forget()
    known.presenter = False


def pytest_collection_modifyitems(items):
    part, _, parts = os.environ.get("CLAW_TEST_PART", "1/1").partition("/")
    items[:] = items[int(part) - 1 :: int(parts)]
