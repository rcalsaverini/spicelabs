from prototype import ThirdPartySpec, make_two_terminal_instance


def reject_three_port_definition() -> None:
    make_two_terminal_instance("X1", ThirdPartySpec())  # expect-error
