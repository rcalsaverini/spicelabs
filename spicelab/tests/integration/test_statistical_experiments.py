"""Physical reference benches for seeded experiments."""

import numpy as np
import pandas as pd
import pytest
from skidl.pyspice import C, DeviceModel, I, Net, Q, R, V
from spicelab.domain.tolerance import DeviceParameter, Normal, Uncertainty, Uniform

from spicelab import (
    DcSweep,
    OperatingPoint,
    Transient,
    circuit_block,
    measure,
    monte_carlo,
    simulate,
)

pytestmark = pytest.mark.integration
SOURCE = "Assumed distribution for an analytical integration reference"


def _rc():
    ground = Net.fetch("0", fixed_name=True)
    vin, out = Net("VIN"), Net("OUT")
    source = V(value="PULSE(0 1 0 1n 1n 1 2)")
    source.ref = "V1"
    source["p"] += vin
    source["n"] += ground
    with circuit_block("filter") as block:
        resistor = R(value=1000)
        resistor.ref = block.ref("R1")
        resistor[1] += vin
        resistor[2] += out
        capacitor = C(value=1e-6)
        capacitor.ref = block.ref("C1")
        capacitor[1] += out
        capacitor[2] += ground


def _tau(result):
    return measure.time_constant(result, "out", final=1)


def test_rc_measurements_track_sampled_values_and_repeat():
    model = Uncertainty(
        variables={
            "resistance": Uniform(800, 1200, SOURCE),
            "capacitance": Normal(1e-6, 0.15e-6, SOURCE, bounds=(0.7e-6, 1.3e-6)),
        },
        devices={
            DeviceParameter("R1__filter", "resistance"): "resistance",
            DeviceParameter("C1__filter", "capacitance"): "capacitance",
        },
    )
    analysis = Transient(1e-5, 0.005, max_step_s=1e-5)
    frame = monte_carlo(_rc, analysis, _tau, trials=5, seed=140, uncertainty=model)
    rerun = monte_carlo(_rc, analysis, _tau, trials=3, seed=140, uncertainty=model)
    pd.testing.assert_frame_equal(frame.iloc[:3], rerun)
    assert frame.attrs["configuration"]["seed"] == 140
    assert frame["status"].eq("ok").all(), frame["error"].tolist()
    for row in frame.itertuples():
        assert row.measurement == pytest.approx(
            row.samples["resistance"] * row.samples["capacitance"], rel=2e-4
        )
    assert _tau(simulate(_rc, analysis)) == pytest.approx(0.001, rel=2e-4)


def _bjts(*, ideal=False):
    ground = Net.fetch("0", fixed_name=True)
    for name in ("left", "right"):
        with circuit_block(name) as block:
            collector, base = block.net("collector"), block.net("base")
            rail = V(value=5)
            rail.ref = block.ref("VCC")
            rail["p"] += collector
            rail["n"] += ground
            injection = I(value=1e-6)
            injection.ref = block.ref("IB")
            injection["p"] += ground
            injection["n"] += base
            model = DeviceModel(f"IDEAL_{name}", "NPN", IS=1e-15, BF=200) if ideal else "BC547"
            q = Q(model=model)
            q.ref = block.ref("Q1")
            q["collector"] += collector
            q["base"] += base
            q["emitter"] += ground


def _imbalance(result):
    return (result["i(vcc__left)"].iloc[0] - result["i(vcc__right)"].iloc[0]) / 1e-6


@pytest.mark.parametrize("shared", [True, False])
def test_independent_and_shared_bjt_model_instances(shared):
    left = DeviceParameter("Q1__left", "BF")
    right = DeviceParameter("Q1__right", "BF")
    gain = Uniform(120, 300, SOURCE)
    model = Uncertainty(
        variables={"left": gain} if shared else {"left": gain, "right": gain},
        devices={left: "left", right: "left" if shared else "right"},
    )
    frame = monte_carlo(
        _bjts,
        OperatingPoint(),
        _imbalance,
        trials=5,
        seed=14,
        uncertainty=model,
        model_includes=["bc547.lib"],
    )
    assert frame["status"].eq("ok").all(), frame["error"].tolist()
    for row in frame.itertuples():
        metadata = row.simulation_metadata["model_configuration"]
        instances = metadata["instances"]
        assert instances["q1__left"]["catalog_model"]["provenance"] == "generic"
        assert instances["q1__left"]["declaration"] != instances["q1__right"]["declaration"]
        delta = row.device_samples["q1__right.bf"] - row.device_samples["q1__left.bf"]
        if shared:
            assert delta == 0
            assert row.measurement == pytest.approx(0, abs=1e-8)
        else:
            # Recombination and Early effect make measured gain distinct from BF
            # for the generic model, but increasing BF still increases collector current.
            assert np.sign(row.measurement) == np.sign(delta)
    if not shared:
        assert frame["measurement"].abs().max() > 1
    nominal = simulate(_bjts, OperatingPoint(), model_includes=["bc547.lib"])
    assert _imbalance(nominal) == pytest.approx(0, abs=1e-8)


def test_independently_instanced_ideal_bjt_gain_matches_the_model():
    model = Uncertainty(
        variables={"left": Uniform(120, 300, SOURCE), "right": Uniform(120, 300, SOURCE)},
        devices={
            DeviceParameter("Q1__left", "BF"): "left",
            DeviceParameter("Q1__right", "BF"): "right",
        },
    )
    frame = monte_carlo(
        _bjts, OperatingPoint(), _imbalance, trials=4, seed=14, uncertainty=model, ideal=True
    )
    assert frame["status"].eq("ok").all(), frame["error"].tolist()
    for row in frame.itertuples():
        # No Early effect, recombination current or series drops in this model.
        assert row.measurement == pytest.approx(
            row.samples["right"] - row.samples["left"], abs=0.003
        )


def _possibly_invalid_bench(*, gate):
    ground = Net.fetch("0", fixed_name=True)
    out = Net("OUT")
    source = V(value=0)
    source.ref = "V1" if gate < 0.5 else "V2"
    source["p"] += out
    source["n"] += ground
    resistor = R(value=1000)
    resistor[1] += out
    resistor[2] += ground


def test_ngspice_failures_and_measurement_failures_are_kept():
    model = Uncertainty(variables={"gate": Uniform(0, 1, SOURCE)}, bench={"gate": "gate"})
    frame = monte_carlo(
        _possibly_invalid_bench,
        DcSweep("V1", 0, 1, 0.1),
        lambda result: measure.crossing(result, "out", level=2),
        trials=8,
        seed=19,
        uncertainty=model,
    )
    assert set(frame["status"]) == {"simulation_failed", "measurement_failed"}
    assert list(frame["trial"]) == list(range(8))
    assert frame["measurement"].isna().all()
    for row in frame.itertuples():
        if row.samples["gate"] >= 0.5:
            assert row.converged is False
            assert "v1" in row.error.lower()
            assert row.diagnostics
        else:
            assert row.converged is True
            assert row.error_type == "ValueError"


@pytest.mark.parametrize("same_path", [False, True], ids=["external-basename", "wrong-kind"])
def test_catalog_provenance_requires_same_model_file_and_kind(tmp_path, same_path):
    from hashlib import sha256

    from InSpice.Spice.Netlist import Circuit

    from spicelab.adapters.device_variation import apply_device_variation
    from spicelab.bootstrap import find_electronics_dir

    models = find_electronics_dir() / "models"
    if same_path:
        (tmp_path / "parts.toml").write_bytes((models / "parts.toml").read_bytes())
        models = tmp_path
    source = tmp_path / "bc547.lib"
    kind = "PNP" if same_path else "NPN"
    contents = f".model BC547 {kind} (IS=1e-15 BF=120)\n".encode()
    source.write_bytes(contents)

    circuit = Circuit("Catalog provenance")
    circuit.Q("1", "c", "b", "0", model="BC547")
    varied = apply_device_variation(circuit, {DeviceParameter("Q1", "BF"): 175}, [source], models)
    assert varied["includes"] == {str(source): sha256(contents).hexdigest()}
    instance = varied["instances"]["q1"]
    assert instance["source"] == str(source)
    assert instance["catalog_model"] is None
    assert f" {kind} " in instance["declaration"]
