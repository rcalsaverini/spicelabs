from dimensional import uF

from t05_dsl import DiodeSpec, PolarizedElectrolyticCapacitorSpec, voltage_doubler


def rejected() -> None:
    voltage_doubler(DiodeSpec(), PolarizedElectrolyticCapacitorSpec(1 * uF), PolarizedElectrolyticCapacitorSpec(10 * uF))  # expect-error
