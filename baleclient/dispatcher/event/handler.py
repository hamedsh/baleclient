import asyncio
import contextvars
import inspect
from dataclasses import dataclass, field
from functools import partial
from typing import Any, Awaitable, Callable, List, Optional, ParamSpec, TypeVar, Union

from magic_filter.magic import MagicFilter as OriginalMagicFilter

from ...filters.base import Filter
from ...utils.magic_filter import MagicFilter

P = ParamSpec("P")
R = TypeVar("R")

CallbackType = Callable[P, Union[R, Awaitable[R]]]


@dataclass
class CallableObject:
    callback: CallbackType
    awaitable: bool = field(init=False)

    def __post_init__(self) -> None:
        self._unwrapped = inspect.unwrap(self.callback)
        self._parameters = inspect.signature(self._unwrapped).parameters
        self.awaitable = inspect.isawaitable(
            self._unwrapped
        ) or inspect.iscoroutinefunction(self._unwrapped)

    async def call(self, *args: Any, **kwargs: Any) -> Any:
        filtered_kwargs = {}

        for name, param in self._parameters.items():
            annotation = param.annotation  # a str under postponed annotations
            if name in kwargs:
                filtered_kwargs[name] = kwargs[name]
            elif (
                getattr(annotation, "__name__", annotation) == "Client"
                and "client" in kwargs
            ):
                filtered_kwargs[name] = kwargs["client"]

        wrapped = partial(self._unwrapped, *args, **filtered_kwargs)
        if self.awaitable:
            return await wrapped()

        loop = asyncio.get_event_loop()
        context = contextvars.copy_context()
        wrapped = partial(context.run, wrapped)
        return await loop.run_in_executor(None, wrapped)


@dataclass
class FilterObject(CallableObject):
    magic: Optional[MagicFilter] = None

    def __post_init__(self) -> None:
        if isinstance(self.callback, OriginalMagicFilter):
            # MagicFilter instance is callable but generates
            # only "CallOperation" instead of applying the filter
            self.magic = self.callback
            self.callback = self.callback.resolve

        super(FilterObject, self).__post_init__()

        if isinstance(self.callback, Filter):
            self.awaitable = True

    async def call(self, *args: Any, **kwargs: Any) -> Any:
        if self.magic is not None:  # pure in-memory check, no thread needed
            return self._unwrapped(*args)
        return await super().call(*args, **kwargs)


@dataclass
class Handler(CallableObject):
    """
    A class that represents an event handler with associated filters and a callback.
    """

    event_type: str
    filters: Optional[List[FilterObject]] = None

    async def check(self, *args: Any, **kwargs: Any) -> bool:
        if not self.filters:
            return True
        for event_filter in self.filters:
            check = await event_filter.call(*args, **kwargs)
            if not check:
                return False
        return True
