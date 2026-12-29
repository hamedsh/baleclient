from typing import TYPE_CHECKING, List

from pydantic import Field, model_validator

from .base import BaleObject
from .peer import Peer


class SelectedMessages(BaleObject):
    """
    Represents a selection of messages for a specific peer (chat or user).

    Attributes:
    - `peer`: identifies the chat or user these messages belong to.
    - `ids`: list of message IDs, decoded as 64-bit varints.
    - `dates`: list of message dates corresponding to each ID, represented as millisecond timestamps,
       also decoded from a nested varint structure.

    The `fix_fields` validator handles decoding the raw varint-encoded lists received from Bale.
    """

    peer: Peer = Field(..., alias="1")
    """The peer (chat or user) from which the messages are selected."""

    ids: List[int] = Field(..., alias="2")
    """List of message IDs, decoded as 64-bit varints."""

    dates: List[int] = Field(..., alias="3")
    """Corresponding list of message timestamps in milliseconds, decoded from nested varints."""

    @model_validator(mode="before")
    @classmethod
    def fix_fields(cls, data: dict) -> dict:
        """
        Pre-processes incoming raw data.

        - Defaults field "2" (message IDs) to an empty list.
        - Unwraps field "3" (dates) from the list under key "1".
        """
        data.setdefault("2", [])
        data["3"] = data.get("3", {}).get("1", [])
        return data

    if TYPE_CHECKING:

        def __init__(
            __pydantic__self__,
            *,
            peer: Peer,
            ids: List[int],
            dates: List[int],
            **__pydantic_kwargs,
        ) -> None:
            super().__init__(peer=peer, ids=ids, dates=dates, **__pydantic_kwargs)
