"""Positive fixture; must not inherit errors from negative_definition.py."""

from typing import assert_type

from shared_module import VALUE

assert_type(VALUE, int)
