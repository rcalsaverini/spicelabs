"""Exercise Python 3.14 PEP 695/696 runtime behavior independently of checkers.

Every assertion below pins an independently expected runtime fact (or an
expected exception type/message). Static checker behavior is reported
separately in report.md; runtime acceptance does not imply static acceptance.
"""

import json
import sys
from collections.abc import Callable
from types import GenericAlias
from typing import (
    Generic,
    Literal,
    NoDefault,
    Protocol,
    TypeAliasType,
    TypeVar,
    get_args,
    get_origin,
)


def expect_raises(
    exception: type[BaseException], call: Callable[[], object]
) -> BaseException:
    try:
        call()
    except exception as exc:
        return exc
    raise AssertionError(f"expected {exception.__name__}")


# PEP 695 aliases are lazy: these are deliberately declared before the
# classes they mention. Accessing __value__ must fail with NameError now.
type Pair[T] = tuple[T, T]
type BlockInstance[P] = Reified[Block[P], P]
type Component[D, P] = Reified[D, P]

lazy_block_error = expect_raises(NameError, lambda: BlockInstance.__value__)
lazy_component_error = expect_raises(NameError, lambda: Component.__value__)
assert "Reified" in str(lazy_block_error)
assert "Reified" in str(lazy_component_error)
assert isinstance(BlockInstance, TypeAliasType)
assert isinstance(Component, TypeAliasType)


class Connectable[P](Protocol):
    @property
    def ports(self) -> P: ...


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


class Definition[I](Protocol):
    def instantiate(self, name: str) -> I: ...


class Block[P]:
    def __init__(self, ports: P) -> None:
        self._ports = ports

    def instantiate(self, name: str) -> BlockInstance[P]:
        return Reified(name, self, self._ports)


class Builder:
    def instantiate[I: Connectable[object]](
        self, name: str, definition: Definition[I]
    ) -> I:
        return definition.instantiate(name)


class Ports:
    pass


class DogPorts(Ports):
    pass


class ResistorSpec:
    pass


class ResistorPorts:
    pass


# Lazy aliases resolve once the referenced classes exist.
type Resistor = Reified[ResistorSpec, ResistorPorts]

assert BlockInstance.__type_params__[0].__name__ == "P"
assert Component.__type_params__[0].__name__ == "D"
assert Component.__type_params__[1].__name__ == "P"
assert get_origin(BlockInstance[int]) is BlockInstance
assert get_args(BlockInstance[int]) == (int,)
assert get_origin(Component[int, str]) is Component
assert get_args(Component[int, str]) == (int, str)

block_instance_value = BlockInstance.__value__
assert get_origin(block_instance_value) is Reified
block_instance_args = get_args(block_instance_value)
assert len(block_instance_args) == 2
assert get_origin(block_instance_args[0]) is Block
block_instance_parameter = BlockInstance.__type_params__[0]
assert get_args(block_instance_args[0]) == (block_instance_parameter,)
assert block_instance_args[1] is block_instance_parameter

component_args = get_args(Component.__value__)
assert get_origin(Component.__value__) is Reified
assert component_args == Component.__type_params__

assert Resistor.__type_params__ == ()
assert isinstance(Resistor, TypeAliasType)
assert get_origin(Resistor.__value__) is Reified
assert get_args(Resistor.__value__) == (ResistorSpec, ResistorPorts)

# Type aliases are neither callable constructors nor runtime classes.
alias_call_error = expect_raises(TypeError, lambda: Resistor("R1"))
assert "not callable" in str(alias_call_error)
alias_isinstance_error = expect_raises(
    TypeError, lambda: isinstance(object(), Resistor)
)
assert "arg 2" in str(alias_isinstance_error)
component_spec = Component[ResistorSpec, ResistorPorts]
assert isinstance(component_spec, GenericAlias)
assert get_origin(component_spec) is Component
assert get_args(component_spec) == (ResistorSpec, ResistorPorts)
component_call_error = expect_raises(TypeError, lambda: component_spec())
assert "not callable" in str(component_call_error)

ports = Ports()
block = Block(ports)
child = block.instantiate("child")
assert type(child) is Reified
assert isinstance(child, Reified)
assert child.name == "child"
assert child.definition is block
assert child.ports is ports
protocol_isinstance_error = expect_raises(
    TypeError, lambda: isinstance(child, Connectable)
)
assert "runtime_checkable" in str(protocol_isinstance_error)
built = Builder().instantiate("grandchild", block)
assert built.definition is block
assert built.ports is ports

# PEP 696 generic defaults and constructor argument defaults are distinct.
class DACPorts[N: int = Literal[8]]:
    def __init__(self, width: int = 8) -> None:
        self.width = width


type DACAlias[N: int = Literal[8]] = DACPorts[N]
type DefaultDAC = DACPorts
type SixteenDAC = DACPorts[Literal[16]]
type FixedAlias = DACAlias[Literal[8]]

dac_parameter = DACPorts.__type_params__[0]
assert dac_parameter.__name__ == "N"
assert dac_parameter.__bound__ is int
assert dac_parameter.has_default() is True
assert dac_parameter.__default__ == Literal[8]
assert dac_parameter.evaluate_default() == Literal[8]
assert dac_parameter.__infer_variance__ is True
assert dac_parameter.__covariant__ is False
assert dac_parameter.__contravariant__ is False

dac_default = DACPorts()
assert dac_default.width == 8
assert not hasattr(dac_default, "__orig_class__")
dac_override = DACPorts(16)
assert dac_override.width == 16
assert not hasattr(dac_override, "__orig_class__")
assert DACPorts[int]().width == 8
assert DACPorts[Literal[8]]().width == 8
assert DACPorts[Literal[8]](16).width == 16
assert DACPorts[int]().__orig_class__ == DACPorts[int]
assert DACPorts[Literal[8]]().__orig_class__ == DACPorts[Literal[8]]
assert get_origin(DACPorts[Literal[8]]) is DACPorts
assert get_args(DACPorts[Literal[8]]) == (Literal[8],)

# Runtime does not enforce the generic upper bound; static checkers do.
wrong_bound = DACPorts[str]()
assert wrong_bound.__orig_class__ == DACPorts[str]
assert wrong_bound.width == 8

alias_parameter = DACAlias.__type_params__[0]
assert alias_parameter.__name__ == "N"
assert alias_parameter.__bound__ is int
assert alias_parameter.has_default() is True
assert alias_parameter.__default__ == Literal[8]
assert alias_parameter.evaluate_default() == Literal[8]
assert isinstance(DACAlias, TypeAliasType)
assert get_origin(DACAlias.__value__) is DACPorts
assert get_args(DACAlias.__value__) == (alias_parameter,)
assert isinstance(DACAlias[Literal[4]], GenericAlias)
assert get_origin(DACAlias[Literal[4]]) is DACAlias
assert get_args(DACAlias[Literal[4]]) == (Literal[4],)
assert isinstance(DefaultDAC, TypeAliasType)
assert DefaultDAC.__type_params__ == ()
assert DefaultDAC.__value__ is DACPorts
assert get_origin(SixteenDAC.__value__) is DACPorts
assert get_args(SixteenDAC.__value__) == (Literal[16],)
assert get_origin(FixedAlias.__value__) is DACAlias
assert get_args(FixedAlias.__value__) == (Literal[8],)

# Default ordering is a compiler rule; runtime accepts non-default after default.
bad_order = expect_raises(
    SyntaxError,
    lambda: compile("class BadDefaultOrder[T = int, U]: pass", "<bad>", "exec"),
)
assert "non-default type parameter" in str(bad_order)
good_namespace: dict[str, object] = {}
exec(compile("class GoodDefaultOrder[T, U = int]: pass", "<good>", "exec"),
     good_namespace)
good_class = good_namespace["GoodDefaultOrder"]
good_params = getattr(good_class, "__type_params__")
assert tuple(parameter.__name__ for parameter in good_params) == ("T", "U")
assert good_params[1].__default__ is int

# PEP 695 runtime syntax accepts a bound that refers to an earlier type
# parameter, although static checkers reject this non-concrete bound.
dependent_source = (
    "from typing import Protocol\n"
    "class C[P](Protocol):\n"
    "    pass\n"
    "def f[P, I: C[P]](i: I) -> P:\n"
    "    raise NotImplementedError\n"
)
dependent_namespace: dict[str, object] = {}
exec(compile(dependent_source, "<dependent-bound>", "exec"), dependent_namespace)
dependent_fn = dependent_namespace["f"]
dependent_params = getattr(dependent_fn, "__type_params__")
assert tuple(parameter.__name__ for parameter in dependent_params) == ("P", "I")
assert str(dependent_params[1].__bound__) == "C[P]"

# Explicit specialization syntax is not supported for generic functions.
def identity[T](value: T) -> T:
    return value


specialization_error = expect_raises(TypeError, lambda: identity[int](1))
assert "not subscriptable" in str(specialization_error)

# Variance/default introspection for PEP 695 and legacy explicit TypeVars.
class ReadOnly[T]:
    def __init__(self, value: T) -> None:
        self._value = value

    @property
    def value(self) -> T:
        return self._value


class Reader[T](Protocol):
    @property
    def value(self) -> T: ...


class Sink[T]:
    def put(self, value: T) -> None:
        pass


T_co = TypeVar("T_co", covariant=True)
T_default = TypeVar("T_default", bound=int, default=Literal[8])


class LegacyReadOnly(Generic[T_co]):
    def __init__(self, value: T_co) -> None:
        self._value = value

    @property
    def value(self) -> T_co:
        return self._value


read_parameter = ReadOnly.__type_params__[0]
assert read_parameter.__name__ == "T"
assert read_parameter.__infer_variance__ is True
assert read_parameter.__covariant__ is False
assert read_parameter.__contravariant__ is False
assert read_parameter.has_default() is False
assert read_parameter.__default__ is NoDefault

reader_parameter = Reader.__type_params__[0]
assert reader_parameter.__infer_variance__ is True
assert reader_parameter.__covariant__ is False
assert reader_parameter.__contravariant__ is False
assert get_origin(ReadOnly[int]) is ReadOnly
assert get_origin(Reader[int]) is Reader

sink_parameter = Sink.__type_params__[0]
assert sink_parameter.__infer_variance__ is True
assert sink_parameter.__covariant__ is False
assert sink_parameter.__contravariant__ is False

assert T_co.__infer_variance__ is False
assert T_co.__covariant__ is True
assert T_co.__contravariant__ is False
assert T_co.has_default() is False
assert T_co.__default__ is NoDefault
assert T_default.__infer_variance__ is False
assert T_default.__covariant__ is False
assert T_default.__contravariant__ is False
assert T_default.has_default() is True
assert T_default.__default__ == Literal[8]
assert T_default.__bound__ is int
assert LegacyReadOnly.__type_params__ == ()
assert LegacyReadOnly.__parameters__ == (T_co,)

assert Pair.__type_params__[0].__name__ == "T"
assert get_origin(Pair.__value__) is tuple
assert get_args(Pair.__value__) == (
    Pair.__type_params__[0],
    Pair.__type_params__[0],
)
assert get_origin(Pair[int]) is Pair
assert get_args(Pair[int]) == (int,)

summary = {
    "python": sys.version.split()[0],
    "lazy_aliases": {
        "before_definitions": [
            type(lazy_block_error).__name__,
            type(lazy_component_error).__name__,
        ],
        "BlockInstance_kind": type(BlockInstance).__name__,
        "BlockInstance_value": str(BlockInstance.__value__),
        "BlockInstance_specialized_origin": str(get_origin(BlockInstance[int])),
        "Component_value": str(Component.__value__),
    },
    "named_alias": {
        "Resistor_kind": type(Resistor).__name__,
        "Resistor_value": str(Resistor.__value__),
        "call_error": str(alias_call_error),
        "isinstance_error": str(alias_isinstance_error),
        "component_specialization_error": str(component_call_error),
        "protocol_isinstance_error": str(protocol_isinstance_error),
    },
    "dac_default": {
        "bound": str(dac_parameter.__bound__),
        "default": str(dac_parameter.__default__),
        "constructor_default_width": dac_default.width,
        "constructor_override_width": dac_override.width,
        "omitted_parameter_has_orig_class": hasattr(dac_default, "__orig_class__"),
        "explicit_specialization": str(DACPorts[int]().__orig_class__),
        "runtime_wrong_bound_accepted": str(wrong_bound.__orig_class__),
        "alias_specialization": str(DACAlias[Literal[4]]),
        "alias_specialization_origin": str(get_origin(DACAlias[Literal[4]])),
        "class_specialization_kind": type(DACPorts[int]).__name__,
        "alias_specialization_kind": type(DACAlias[Literal[4]]).__name__,
        "fixed_alias_value_origin": str(get_origin(FixedAlias.__value__)),
    },
    "generic_rules": {
        "bad_default_order": str(bad_order),
        "dependent_bound_compiles_and_executes": True,
        "dependent_bound_repr": str(dependent_params[1].__bound__),
        "explicit_function_specialization": str(specialization_error),
    },
    "variance": {
        "pep695_infer_variance": read_parameter.__infer_variance__,
        "pep695_explicit_covariant": read_parameter.__covariant__,
        "pep695_explicit_contravariant": read_parameter.__contravariant__,
        "protocol_infer_variance": reader_parameter.__infer_variance__,
        "sink_infer_variance": sink_parameter.__infer_variance__,
        "legacy_infer_variance": T_co.__infer_variance__,
        "legacy_covariant": T_co.__covariant__,
        "legacy_has_default": T_co.has_default(),
        "legacy_default_is_nodefault": T_co.__default__ is NoDefault,
        "legacy_typevar_default": str(T_default.__default__),
        "legacy_class_type_params": str(LegacyReadOnly.__type_params__),
        "legacy_class_parameters": str(LegacyReadOnly.__parameters__),
    },
}
print(json.dumps(summary, indent=2))
print("runtime probe: PASS (all independent assertions succeeded)")
