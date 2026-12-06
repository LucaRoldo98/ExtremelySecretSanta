"""User-specific message customization kept outside Telegram handlers."""

from backend.adapters.telegram.commands import MessageKey


DEFAULT_CUSTOM_MESSAGES: dict[str, dict[str, str]] = {
    "stoezz": {
        MessageKey.GET_SECRET_SANTA.value: "Niente putti quest anno",
    },
}


def custom_messages_for(username: str | None) -> dict[str, str]:
    return dict(DEFAULT_CUSTOM_MESSAGES.get((username or "").lower(), {}))
