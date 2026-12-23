from t05_dsl import Connectable, Definition, DividerPorts, Timer555Def


def requires_timer(value: Timer555Def) -> None:
    pass


def rejected(definition: Definition[Connectable[DividerPorts]]) -> None:
    requires_timer(definition)  # expect-error
