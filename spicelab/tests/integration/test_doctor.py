import pytest
from spicelab.adapters.ngspice_env import doctor_check


@pytest.mark.integration
def test_doctor_op():
    status = doctor_check()
    assert status.libngspice is not None
    assert status.op_check.startswith("ok")
