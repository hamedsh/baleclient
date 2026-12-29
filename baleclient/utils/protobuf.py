"""Schema-driven protobuf codec.

The rest of the library works with dicts keyed by field number ("1", "2", ...);
this module converts them to and from the messages in ``baleclient/proto``.
"""

from typing import Any, Dict, Type

from google.protobuf.descriptor import FieldDescriptor
from google.protobuf.message import Message

from ..proto import request_pb2, response_pb2

# Only the names that differ between the Python classes and the .proto messages.
_REQUEST_NAMES = {
    "EditChannelUsername": "EditChannelNick",
    "GetFileUploadUrl": "GetNasimFileUploadUrl",
    "GetFileUrl": "GetNasimFileUrl",
    "GetGroupInviteURL": "GetGroupInviteUrl",
    "GetMessagesViews": "GetMessageViews",
    "PinGroupMessage": "PinMessage",
    "PinMessage": "PinMessages",
    "RemoveAllPins": "RemovePin",
    "RevokeInviteURL": "RevokeInviteUrl",
    "SearchContact": "SearchContacts",
    "SendReport": "ReportInappropriateContent",
    "UnbanUser": "UnBanUser",
}

_RESPONSE_NAMES = {
    "BannedUsersResponse": "GetBannedUsers",
    "BlockedUsersResponse": "InfoPeers",
    "ContactResponse": "SearchContacts",
    "ContactsResponse": "ImportContacts",
    "DialogResponse": "LoadDialogs",
    "FileUploadInfo": "GetNasimFileUploadUrl",
    "FileURLResponse": "GetNasimFileUrl",
    "FullGroupResponse": "GetFullGroup",
    "FullUsersResponse": "LoadFullUsers",
    "GetPinsResponse": "GetPins",
    "GroupCreatedResponse": "CreateGroup",
    "HistoryResponse": "LoadHistory",
    "InviteResponse": "InviteUsers",
    "InviteURLResponse": "GetGroupInviteUrl",
    "JoinedGroupResponse": "JoinGroup",
    "MemberPermissionsResponse": "GetMemberPermissions",
    "MembersResponse": "LoadMembers",
    "MessageResponse": "SendMessage",
    "NickNameAvailable": "CheckNickName",
    "PacketResponse": "OpenGiftPacket",
    "ParametersResponse": "GetParameters",
    "PhoneAuthResponse": "StartPhoneAuth",
    "ReactionListResponse": "GetMessageReactionsList",
    "ReactionSentResponse": "MessageSetReaction",
    "ReactionsResponse": "GetMessagesReactions",
    "UpvotersResponse": "GetMessageUpvoters",
    "UsersResponse": "LoadUsers",
    "ValidateCodeResponse": "Auth",
    "ViewsResponse": "GetMessageViews",
    "WalletResponse": "GetMyKifpools",
}


def request_type(method: Any) -> Type[Message]:
    name = type(method).__name__
    return getattr(request_pb2, _REQUEST_NAMES.get(name, name))


def response_type(model: type) -> Type[Message]:
    name = model.__name__
    return getattr(response_pb2, _RESPONSE_NAMES.get(name, name))


def _is_repeated(field: FieldDescriptor) -> bool:
    repeated = getattr(field, "is_repeated", None)  # protobuf >= 6.32
    if repeated is None:
        return field.label == FieldDescriptor.LABEL_REPEATED
    return repeated


def _scalar(field: FieldDescriptor, value: Any) -> Any:
    if isinstance(value, dict):  # an unexpected {"1": x} wrapper
        value = value.get("1", b"" if field.type == field.TYPE_BYTES else None)
    if field.type == field.TYPE_BYTES and isinstance(value, str):
        return value.encode("utf-8")
    return value


def _fill(message: Message, data: Any) -> None:
    fields = message.DESCRIPTOR.fields_by_number
    if isinstance(data, list):  # one row of a nested list, e.g. a keyboard
        data = {"1": data}
    elif data is True and not message.DESCRIPTOR.fields:
        return
    elif not isinstance(data, dict):  # a bare value for a wrapper such as Int64Value
        data = {"1": data}

    for key, value in data.items():
        if value is None:
            continue

        field = fields.get(int(key))
        if field is None:
            raise ValueError(f"{message.DESCRIPTOR.full_name} has no field {key}")

        if _is_repeated(field):
            if value == {}:
                continue
            items = value if isinstance(value, list) else [value]
            target = getattr(message, field.name)
            for item in items:
                if field.message_type is None:
                    target.append(_scalar(field, item))
                else:
                    _fill(target.add(), item)
        elif field.message_type is not None:
            if value is False and not field.message_type.fields:
                continue  # a presence flag, e.g. MessageContent.empty
            target = getattr(message, field.name)
            target.SetInParent()  # keep empty messages on the wire
            _fill(target, value)
        else:
            value = _scalar(field, value)
            if value is not None:
                setattr(message, field.name, value)


def _to_dict(message: Message) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    for field, value in message.ListFields():
        if field.message_type is not None:
            value = (
                [_to_dict(item) for item in value]
                if _is_repeated(field)
                else _to_dict(value)
            )
        elif _is_repeated(field):
            value = list(value)
        result[str(field.number)] = value
    return result


class ProtoBuf:
    def encode(self, data: Dict[str, Any], message_type: Type[Message]) -> bytes:
        message = message_type()
        _fill(message, data)
        return message.SerializeToString()

    def decode(self, data: bytes, message_type: Type[Message]) -> Dict[str, Any]:
        return _to_dict(message_type.FromString(data))
