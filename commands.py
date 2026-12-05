"""Stable command and message-key names shared by adapters and policy code."""

from enum import Enum


class BotCommand(str, Enum):
    JOIN = "join"
    START = "start_secret_santa"
    NEW = "new_secret_santa"
    BLOCK_CIRCLE = "block_circle"
    BLOCK_PAIR = "block_pair"
    PARTICIPANTS = "participants"
    GET = "get_secret_santa"
    SHOW_CIRCLE = "show_circle"


class MessageKey(str, Enum):
    GET_SECRET_SANTA = BotCommand.GET.value
