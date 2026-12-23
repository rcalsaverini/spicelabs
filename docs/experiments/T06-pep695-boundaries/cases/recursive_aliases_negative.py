"""Negative recursive-alias and alias-specialization fixtures (self-contained)."""



type Component[D, P] = Reified[D, P]
type BlockInstance[P] = Reified[Block[P], P]


class Reified[D, P]:
    def __init__(self, name: str, definition: D, ports: P) -> None:
        self._name = name
        self._definition = definition
        self._ports = ports

    @property
    def name(self) -> str:
        return self._name

    @property
    def definition(self) -> D:
        return self._definition

    @property
    def ports(self) -> P:
        return self._ports


class Block[P]:
    def __init__(self, ports: P) -> None:
        self._ports = ports

    def instantiate(self, name: str) -> BlockInstance[P]:
        return Reified(name, self, self._ports)


class Ports:
    pass


class OtherPorts:
    pass


class ResistorSpec:
    pass


class ResistorPorts:
    pass


def reject_mismatched_component_ports() -> Component[ResistorSpec, ResistorPorts]:
    return Reified("bad", ResistorSpec(), OtherPorts())  # expect-error


def reject_mismatched_block_instance() -> BlockInstance[Ports]:
    return Reified("bad", Block(Ports()), OtherPorts())  # expect-error


def reject_mismatched_block_ports() -> Block[Ports]:
    return Block[Ports](OtherPorts())  # expect-error
