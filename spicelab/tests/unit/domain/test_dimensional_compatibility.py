"""Spicelab keeps its original unit import paths as aliases to dimensional."""

import importlib
import pickle
from typing import assert_type

from spicelab.domain import V, kOhm
from spicelab.domain.quantities import Resistance as LegacyResistance
from spicelab.domain.quantity import Quantity as LegacyQuantity
from spicelab.domain.units import mA as legacy_mA

import dimensional
from dimensional import Current, Resistance, Voltage
from spicelab import domain


def test_public_units_are_shared() -> None:
    for name in domain.__all__:
        assert getattr(domain, name) is getattr(dimensional, name)

    assert LegacyResistance is Resistance
    assert LegacyQuantity is dimensional.Quantity
    assert legacy_mA is dimensional.mA


def test_legacy_submodules_share_public_objects() -> None:
    for module_name in ("dimension", "prefixes", "quantities", "quantity", "units"):
        legacy = importlib.import_module(f"spicelab.domain.{module_name}")
        standalone = importlib.import_module(f"dimensional.{module_name}")
        for name in vars(legacy):
            if not name.startswith("_"):
                assert getattr(legacy, name) is getattr(standalone, name)


def test_dimensional_arithmetic_across_import_paths() -> None:
    voltage = assert_type(5 * V, Voltage)
    resistance = assert_type(10 * kOhm, Resistance)
    current = assert_type(voltage / resistance, Current)
    assert current.is_close(0.5 * dimensional.mA)


def test_legacy_pickle_class_path() -> None:
    assert pickle.loads(b"cspicelab.domain.quantities\nResistance\n.") is Resistance
