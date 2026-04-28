"""Synchronization decorators and calling-convention markers/bridges.

Provides ``synchronized`` for thread and async locking, ``mark_as_sync``
and ``mark_as_async`` for declaring the effective calling convention of a
wrapped callable (without converting it), and ``async_to_sync`` /
``sync_to_async`` for bridging between the two.
"""

import asyncio
import sys
from functools import partial
from inspect import (
    CO_ASYNC_GENERATOR,
    CO_COROUTINE,
    CO_GENERATOR,
    CO_ITERABLE_COROUTINE,
    iscoroutinefunction,
)
from threading import Lock, RLock

from .__wrapt__ import BoundFunctionWrapper, CallableObjectProxy, FunctionWrapper
from .decorators import decorator

# Calling-convention marker wrappers. These manipulate __code__.co_flags
# so that inspect.iscoroutinefunction() reports the intended calling
# convention, which lets stdlib code and the synchronized() decorator
# auto-select the correct sync or async wrapping behaviour even when
# stacked decorators change the effective convention (for example an
# inner decorator that invokes an async def via asyncio.run()).


class _SyncCodeProxy(CallableObjectProxy):

    def __init__(self, wrapped, generator=None):
        super().__init__(wrapped)
        self._self_generator = generator

    @property
    def co_flags(self):
        pass


class _SyncFunctionSurrogate(CallableObjectProxy):

    def __init__(self, wrapped, generator=None):
        super().__init__(wrapped)
        self._self_generator = generator

    @property
    def __code__(self):
        return _SyncCodeProxy(self.__wrapped__.__code__, self._self_generator)


class _BoundSyncFunctionWrapper(BoundFunctionWrapper):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._self_is_not_coroutine = True

    @property
    def __func__(self):
        return _SyncFunctionSurrogate(
            self.__wrapped__.__func__, self._self_parent._self_generator
        )


class _SyncFunctionWrapper(FunctionWrapper):

    __bound_function_wrapper__ = _BoundSyncFunctionWrapper

    def __init__(self, wrapped, wrapper, generator=None):
        super().__init__(wrapped, wrapper)
        self._self_is_not_coroutine = True
        self._self_generator = generator

    @property
    def __code__(self):
        return _SyncCodeProxy(self.__wrapped__.__code__, self._self_generator)


class _AsyncCodeProxy(CallableObjectProxy):

    def __init__(self, wrapped, generator=None):
        super().__init__(wrapped)
        self._self_generator = generator

    @property
    def co_flags(self):
        pass


class _AsyncFunctionSurrogate(CallableObjectProxy):

    def __init__(self, wrapped, generator=None):
        super().__init__(wrapped)
        self._self_generator = generator

    @property
    def __code__(self):
        return _AsyncCodeProxy(self.__wrapped__.__code__, self._self_generator)


class _BoundAsyncFunctionWrapper(BoundFunctionWrapper):

    @property
    def __func__(self):
        return _AsyncFunctionSurrogate(
            self.__wrapped__.__func__, self._self_parent._self_generator
        )


class _AsyncFunctionWrapper(FunctionWrapper):

    __bound_function_wrapper__ = _BoundAsyncFunctionWrapper

    def __init__(self, wrapped, wrapper, generator=None):
        super().__init__(wrapped, wrapper)
        self._self_generator = generator

    @property
    def __code__(self):
        return _AsyncCodeProxy(self.__wrapped__.__code__, self._self_generator)


def mark_as_sync(wrapped=None, /, *, generator=None):
    """Mark a callable as synchronous from the perspective of calling
    convention detection. The returned wrapper is a pass-through that
    reports `inspect.iscoroutinefunction()` as False regardless of
    whether the underlying callable is declared `async def`. Useful
    when a stacked decorator has already collapsed an async function
    into a synchronous one (for example by using `asyncio.run()`).

    The `generator` keyword toggles the sync generator bit
    (`CO_GENERATOR`) on the resulting wrapper. Tri-state:

    - `None` (default): auto. Preserve generator-ness from the input --
      if the input was an async generator, the wrapper reports as a sync
      generator; otherwise CO_GENERATOR is copied through unchanged.
    - `True`: force CO_GENERATOR on. Wrapper reports as a sync generator.
    - `False`: force CO_GENERATOR off. Wrapper reports as a plain sync
      function even if the input had CO_GENERATOR set.

    Regardless of `generator`, CO_COROUTINE, CO_ASYNC_GENERATOR, and
    CO_ITERABLE_COROUTINE are all cleared (sync means none of those).
    """
    pass


def mark_as_async(wrapped=None, /, *, generator=None):
    """Mark a callable as asynchronous from the perspective of calling
    convention detection. The returned wrapper reports
    `inspect.iscoroutinefunction()` as True regardless of whether the
    underlying callable is declared `async def`. Useful when a stacked
    decorator returns a coroutine from a plain `def` wrapper.

    The `generator` keyword chooses between coroutine function and
    async generator reporting. Tri-state:

    - `None` (default): auto. If the input was a sync or async
      generator, the wrapper reports as an async generator
      (`CO_ASYNC_GENERATOR`); otherwise it reports as a coroutine
      function (`CO_COROUTINE`).
    - `True`: force async generator reporting (`CO_ASYNC_GENERATOR` set,
      `CO_COROUTINE` cleared). These two flags are mutually exclusive at
      the CPython code-object level.
    - `False`: force coroutine function reporting (`CO_COROUTINE` set,
      `CO_ASYNC_GENERATOR` cleared).

    CO_GENERATOR and CO_ITERABLE_COROUTINE are always cleared (the
    async path does not use either).
    """
    pass


def async_to_sync(wrapped):
    """Adapt an async callable so it can be called synchronously. Each
    call runs the coroutine to completion via `asyncio.run()`. The
    returned wrapper reports as synchronous under
    `inspect.iscoroutinefunction()`. Naming follows the asgiref
    convention."""
    pass


def sync_to_async(wrapped):
    """Adapt a sync callable so it can be awaited. Each call dispatches
    the synchronous work to the default executor via
    `loop.run_in_executor()`. The returned wrapper reports as
    asynchronous under `inspect.iscoroutinefunction()`. Naming follows
    the asgiref convention."""
    pass


def _synchronized_is_async_lock(obj):
    pass


def _synchronized_is_async_callable(obj):
    # Walk the __wrapped__ chain, returning True as soon as any layer
    # declares itself a coroutine function. A sync marker wrapper can
    # carry an authoritative `_self_is_not_coroutine` attribute that
    # short-circuits the walk before it descends into a genuinely
    # async inner layer. Cycle / runaway-chain protection modelled on
    # inspect.unwrap().

    pass


# Decorator for implementing thread synchronization. It can be used as a
# decorator, in which case the synchronization context is determined by
# what type of function is wrapped, or it can also be used as a context
# manager, where the user needs to supply the correct synchronization
# context. It is also possible to supply an object which appears to be a
# synchronization primitive of some sort, by virtue of having release()
# and acquire() methods. In that case that will be used directly as the
# synchronization primitive without creating a separate lock against the
# derived or supplied context.


def synchronized(wrapped):
    """Depending on the nature of the `wrapped` object, will either return a
    decorator which can be used to wrap a function or method, or a context
    manager, both of which will act accordingly depending on how used, to
    synchronize access to calling of the wrapped function, or the block of
    code within the context manager. If it is an object which is a
    synchronization primitive, such as a threading Lock, RLock, Semaphore,
    Condition, or Event, then it is assumed that the object is to be used
    directly as the synchronization primitive, otherwise a lock is created
    automatically and attached to the wrapped object and used as the
    synchronization primitive.

    Async functions are supported: if the wrapped callable is an async
    function, an `asyncio.Lock` is created for the context and the wrapper
    awaits the lock. The returned object also exposes `__aenter__` and
    `__aexit__` so it can be used with `async with` to synchronise a block
    of code using an independent per-context `asyncio.Lock`. If an object
    with coroutine `acquire`/`release` methods (such as an `asyncio.Lock`)
    is supplied directly, the returned decorator and context manager will
    use it via the async protocol.
    """
    pass


synchronized._synchronized_meta_lock = Lock()  # type: ignore[attr-defined]
