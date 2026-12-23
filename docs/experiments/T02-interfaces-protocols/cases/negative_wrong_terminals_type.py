from prototype import WrongTerminalsPorts, accept_two_terminal_interface


def reject_three_terminal_tuple(value: WrongTerminalsPorts) -> None:
    accept_two_terminal_interface(value)  # expect-error
