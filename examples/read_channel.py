"""Log in with a phone number and print the latest messages of a channel.

    python examples/read_channel.py

The first run asks for your phone number (98XXXXXXXXXX) and the code Bale sends
you, then saves the credential to reader.bale. Later runs reuse that file.
The file is a full login to your account: do not share or commit it.
"""

import asyncio
from datetime import datetime

from baleclient import Client
from baleclient.enums import ChatType
from baleclient.types import Message

CHANNEL = "caronline"  # username without the @
LIMIT = 20


def describe(msg: Message) -> str:
    if msg.content.bot_message:  # a message with inline buttons
        msg_content = msg.content.bot_message.message
    else:
        msg_content = msg.content

    if msg_content.text:
        return msg_content.text.value
    if msg_content.document:
        doc = msg_content.document
        caption = doc.caption.content if doc.caption else None
        return f"[file: {doc.name}] {caption or ''}"
    return "[other message type]"


async def main():
    client = Client(session_file="reader.bale")
    await client.start(run_in_background=True)  # logs in first if needed
    try:
        found = await client.search_username(CHANNEL)
        if found.group is None:
            print(f"@{CHANNEL} is not a public channel or group")
            return

        messages = await client.load_history(
            found.group.id, ChatType.CHANNEL, limit=LIMIT
        )
        for msg in sorted(messages, key=lambda m: m.date):
            date = datetime.fromtimestamp(msg.date / 1000)
            print(f"{date:%Y-%m-%d %H:%M}  {describe(msg)}\n")
    finally:
        await client.stop()


asyncio.run(main())
