"""Outbound Telegram adapter."""

from backend.domain.models import User


class TelegramMessageSender:
    def __init__(self, bot):
        self.bot = bot

    async def send_private_text(self, user: User, text: str) -> None:
        await self.bot.send_message(chat_id=user.id, text=text)
