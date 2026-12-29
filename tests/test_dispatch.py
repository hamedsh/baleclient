"""Run with: python -m tests.test_dispatch (or pytest)."""

import asyncio
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

from baleclient import Client, Dispatcher, F


def _update(event_type, event):
    return NS(body=NS(current_event=(event_type, event)))


async def _run():
    dp = Dispatcher()
    seen = []

    @dp.message(F.text == "hi")
    async def on_message(msg: "Message", client: "Client"):
        seen.append(("message", msg.message_id, client is not None))

    @dp.message_deleted()
    async def on_deleted(event):
        seen.append(("deleted", event))

    with tempfile.TemporaryDirectory() as tmp:
        client = Client(dp, session_file=Path(tmp) / "test.bale")

    await client.handle_update(_update("message_deleted", 1))
    await client.handle_update(_update("message", NS(text="no", message_id=1)))

    client._ignored_messages.targets.add(2)  # as send_message does
    echo = _update("message", NS(text="hi", message_id=2))
    await client.handle_update(echo)  # our own echo: skipped once
    await client.handle_update(echo)

    assert seen == [("deleted", 1), ("message", 2, True)], seen
    assert not client._ignored_messages.targets


def test_dispatch():
    asyncio.run(_run())


if __name__ == "__main__":
    test_dispatch()
    print("ok")
