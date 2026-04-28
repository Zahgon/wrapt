"""The `with_signature` decorator: override the signature (and related
introspection attributes) of a wrapped callable without mutating the wrapped
function itself. Accepts a prototype callable, a prebuilt `inspect.Signature`,
or a factory that derives a signature from the wrapped function at decoration
time.

This replaces the need for the `adapter=` argument of `wrapt.decorator`,
which is planned for deprecation.
"""

from inspect import CO_VARARGS, CO_VARKEYWORDS, Parameter, Signature
from inspect import signature as _inspect_signature

from .__wrapt__ import (
    BaseObjectProxy,
    BoundFunctionWrapper,
    CallableObjectProxy,
    FunctionWrapper,
)

_MISSING = object()


def _cached(attr):
    """Read-only property that memoizes its derivation in a `_self_*` slot.

    `functools.cached_property` is unusable on ObjectProxy subclasses: wrapt
    overrides `__dict__` with a property returning the wrapped object's dict,
    so cached_property's `instance.__dict__[name] = value` would mutate the
    wrapped function. Storing under a `_self_*` name routes through wrapt's
    own setattr handling and lands in the proxy's real instance dict. Using
    a `@property` (data descriptor) also ensures we win over any value
    copied into the instance dict by `FunctionWrapper.__init__`.
    """
    pass


def _derive_annotations(sig):
    pass


def _derive_defaults(sig):
    pass


def _derive_kwdefaults(sig):
    pass


def _derive_varnames(sig):
    pass


class _SignatureCode(BaseObjectProxy):
    """Code-object proxy deriving argument-related co_* attrs from a Signature.

    Non-argument bits (co_flags for coroutine/generator, co_filename, etc.)
    fall through to the wrapped function's real __code__.
    """

    def __init__(self, wrapped, signature):
        super().__init__(wrapped)
        self._self_signature = signature

    def _derive(self, attr):
        pass

    co_argcount = _cached("co_argcount")
    co_posonlyargcount = _cached("co_posonlyargcount")
    co_kwonlyargcount = _cached("co_kwonlyargcount")
    co_varnames = _cached("co_varnames")
    co_flags = _cached("co_flags")


class _SignatureMixin:
    """Shared Signature-derived introspection attrs for wrapper + surrogate."""

    def _derive(self, attr):
        pass

    @property
    def __signature__(self):
        return self._self_signature

    __annotations__ = _cached("__annotations__")
    __defaults__ = _cached("__defaults__")
    __kwdefaults__ = _cached("__kwdefaults__")
    __code__ = _cached("__code__")


class _SignatureFunctionSurrogate(_SignatureMixin, CallableObjectProxy):
    """Function surrogate exposing Signature-derived introspection attrs.

    Used as __func__ of a bound wrapper so that inspect.signature -- which
    treats the bound wrapper as a MethodType and consults __func__ -- sees
    our override and strips self/cls correctly.
    """

    def __init__(self, wrapped, signature):
        super().__init__(wrapped)
        self._self_signature = signature


class _BoundSignatureFunctionWrapper(BoundFunctionWrapper):
    @property
    def __func__(self):
        return _SignatureFunctionSurrogate(
            self.__wrapped__.__func__, self._self_parent._self_signature
        )

    @property
    def __signature__(self):
        return self._self_parent._self_signature


class _SignatureFunctionWrapper(_SignatureMixin, FunctionWrapper):
    __bound_function_wrapper__ = _BoundSignatureFunctionWrapper

    def __init__(self, wrapped, wrapper, signature):
        super().__init__(wrapped, wrapper)
        self._self_signature = signature

    @property
    def __func__(self):
        return _SignatureFunctionSurrogate(self.__wrapped__, self._self_signature)


def with_signature(wrapped=None, /, *, prototype=None, signature=None, factory=None):
    """Override the signature of a wrapped callable.

    Exactly one of `prototype`, `signature`, or `factory` must be supplied:

    - `prototype`: a callable whose signature will be used.
    - `signature`: a prebuilt `inspect.Signature` object.
    - `factory`: a callable `factory(wrapped)` invoked at decoration time
      that returns either a `Signature` or a prototype callable.

    The resulting wrapper exposes the override via `__signature__`, and
    derives `__annotations__`, `__defaults__`, `__kwdefaults__`, and the
    argument-related attributes of `__code__` from the same source. The
    wrapped function is not mutated. Calling behaviour is unchanged.
    """
    pass
