"""The inspect.formatargspec() function was dropped in Python 3.11 but we need
it for when constructing signature changing decorators based on result of
inspect.getfullargspec(). The code here implements inspect.formatargspec() based
on Parameter and Signature from inspect module, which were added in Python 3.6.
Thanks to Cyril Jouve for the implementation.
"""

from inspect import Parameter, Signature
from typing import Any, Callable, List, Mapping, Optional, Sequence, Tuple


def formatargspec(
    args: List[str],
    varargs: Optional[str] = None,
    varkw: Optional[str] = None,
    defaults: Optional[Tuple[Any, ...]] = None,
    kwonlyargs: Optional[Sequence[str]] = None,
    kwonlydefaults: Optional[Mapping[str, Any]] = None,
    annotations: Mapping[str, Any] = {},
    formatarg: Callable[[str], str] = str,
    formatvarargs: Callable[[str], str] = lambda name: "*" + name,
    formatvarkw: Callable[[str], str] = lambda name: "**" + name,
    formatvalue: Callable[[Any], str] = lambda value: "=" + repr(value),
    formatreturns: Callable[[Any], str] = lambda text: " -> " + text,
    formatannotation: Callable[[Any], str] = lambda annot: " -> " + repr(annot),
) -> str:
    pass
