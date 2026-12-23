from prototype import Inductor, Resistor, requires_resistor, same_type


def reject_widened_component_pair(
    resistor: Resistor, inductor: Inductor
) -> None:
    requires_resistor(same_type(resistor, inductor))  # expect-error
