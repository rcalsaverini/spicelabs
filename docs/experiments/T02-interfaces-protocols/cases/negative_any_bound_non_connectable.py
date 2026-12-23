from prototype import make_instance_any


class PlainDefinition:
    def instantiate(self, name: str) -> int:
        return 1


def reject_non_connectable_result() -> None:
    make_instance_any("x", PlainDefinition())  # expect-error
