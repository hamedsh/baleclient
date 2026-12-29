"""Run with: python -m tests.test_codec (or pytest)."""

from baleclient.proto import request_pb2, struct_pb2
from baleclient.utils import ProtoBuf

codec = ProtoBuf()


def test_round_trip():
    data = {
        "1": {"1": 1, "2": 2**40},
        "2": [-(2**62), 7],
        "3": [{"1": {"1": 1, "2": 3}, "3": {"1": 5}}],  # nested + wrapper
    }
    raw = codec.encode(data, request_pb2.ForwardMessages)
    assert codec.decode(raw, request_pb2.ForwardMessages) == data


def test_wrappers_and_presence_flags():
    # bare int for Int64Value, False/True for an empty message
    data = {"1": 5, "3": {"5": False}, "5": {"3": 9}}
    out = codec.decode(codec.encode(data, request_pb2.SendMessage), request_pb2.SendMessage)
    assert out == {"1": {"1": 5}, "3": {}, "5": {"3": {"1": 9}}}
    assert codec.encode({"5": True}, struct_pb2.Message) == b"\x2a\x00"


def test_unknown_field_is_an_error():
    try:
        codec.encode({"99": 1}, request_pb2.SignOut)
    except ValueError:
        return
    raise AssertionError("expected ValueError")


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
    print("ok")
