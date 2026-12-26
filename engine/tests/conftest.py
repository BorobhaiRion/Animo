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


@pytest.fixture(autouse=True)
def no_real_models(monkeypatch):
    """A model needs 5 GB of memory. A test that starts one by accident, many times over, stops the whole PC."""
    from generator import llm

    def refuse(self, options):
        raise AssertionError("A test tried to start a real model.")

    monkeypatch.setattr(llm.LocalModel, "_start", refuse)


def pytest_collection_modifyitems(items):
    part, _, parts = os.environ.get("CLAW_TEST_PART", "1/1").partition("/")
    items[:] = items[int(part) - 1 :: int(parts)]
