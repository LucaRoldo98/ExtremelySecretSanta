"""Telegram composition root and inbound adapter."""

from __future__ import annotations

import os
import logging

from telegram import BotCommand as TelegramBotCommand, Update
from telegram.error import TelegramError
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters

from backend.adapters.telegram.commands import MessageKey
from backend.adapters.telegram.commands import BotCommand
from backend.application.service import SecretSantaService
from backend.adapters.telegram.user_messages import custom_messages_for
from backend.domain.models import CircleAlreadySeen, User
from backend.repositories.storage import JsonSessionStore
from backend.adapters.telegram.telegram_adapter import TelegramMessageSender

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
ASSIGNMENTS_FILENAME = os.environ.get("ASSIGNMENTS_FILENAME", "assignments.json")
SHOW_CIRCLE = os.environ.get("SHOW_CIRCLE", "false").lower() in {"1", "true", "yes"}
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
LOG_INCOMING_MESSAGES = os.environ.get("LOG_INCOMING_MESSAGES", "true").lower() in {"1", "true", "yes"}
logging.basicConfig(level=getattr(logging, LOG_LEVEL, logging.INFO), format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("secret_santa_bot")
# Keep transport/framework chatter out of the console; application logs remain
# available through the secret_santa_bot logger above.
for noisy_logger in ("httpx", "httpcore", "telegram", "telegram.ext"):
    logging.getLogger(noisy_logger).setLevel(logging.WARNING)


def telegram_user(user) -> User:
    return User(user.id, user.username, user.first_name, user.last_name, custom_messages_for(user.username))


def chat_title(chat) -> str:
    return getattr(chat, "title", None) or ""


def resolve_participants(session, arguments: list[str]) -> tuple[list[str], list[User | None]]:
    raw = " ".join(arguments)
    requested = [value.strip().lstrip("@") for value in (raw.split(",") if "," in raw else arguments) if value.strip()]
    by_id = {str(participant.id): participant for participant in session.participants}
    by_username = {participant.username.lower(): participant for participant in session.participants if participant.username}
    by_display_name = {" ".join(participant.display_name.split()).casefold(): participant for participant in session.participants}
    users = [by_id.get(value) or by_username.get(value.lower()) or by_display_name.get(" ".join(value.split()).casefold()) for value in requested]
    return requested, users


async def is_group_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    chat = update.effective_chat
    user = update.effective_user
    if not chat or chat.type not in {"group", "supergroup"}:
        await update.message.reply_text("This command can only be used in a group.")
        return False
    member = await context.bot.get_chat_member(chat.id, user.id)
    if member.status not in {"administrator", "creator"}:
        await update.message.reply_text("Only group administrators can use this command.")
        return False
    return True


async def join_secret_santa(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat
    if not chat or chat.type not in {"group", "supergroup"}:
        await update.message.reply_text("Join from the group chat, not a private chat.")
        return
    service: SecretSantaService = context.application.bot_data["service"]
    logger.info("/join requested by user=%s in chat=%s", update.effective_user.id, chat.id)
    try:
        session = service.join(chat.id, telegram_user(update.effective_user), chat_title(chat))
    except RuntimeError as exc:
        logger.warning("/join rejected for user=%s in chat=%s: %s", update.effective_user.id, chat.id, exc)
        await update.message.reply_text(str(exc))
        return
    logger.info("User joined: user=%s chat=%s participant_count=%s", update.effective_user.id, chat.id, len(session.participants))
    await update.message.reply_text(f"You joined the Secret Santa draw. Current participants: {len(session.participants)}.")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Available commands:\n"
        "/join — join the upcoming draw\n"
        "/start_secret_santa — start the draw (admin)\n"
        "/new_secret_santa — create a new draw (admin)\n"
        "/participants — list registered users and IDs (admin)\n"
        "/block_circle — block a historical circle (admin)\n"
        "/block_pair — prevent two users gifting to each other (admin)\n"
        "/get_secret_santa — receive your assignment\n"
        "/show_circle on|off — control debug circle output (admin)\n"
        "/help — show this help"
    )


async def log_incoming_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not LOG_INCOMING_MESSAGES or not update.effective_message:
        return
    message = update.effective_message
    user = update.effective_user
    chat = update.effective_chat
    text = message.text or message.caption or "<non-text message>"
    logger.info("Incoming message: user=%s chat=%s type=%s text=%r", user.id if user else None, chat.id if chat else None, chat.type if chat else None, text)


async def start_secret_santa(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await is_group_admin(update, context):
        return
    service: SecretSantaService = context.application.bot_data["service"]
    chat = update.effective_chat
    logger.info("/start_secret_santa requested by user=%s in chat=%s", update.effective_user.id, chat.id)
    session = service.get_session(chat.id, chat_title(chat))
    if session.started:
        await update.message.reply_text("Secret Santa assignments were already done! Use /new_secret_santa for a new draw.")
        return
    try:
        session = service.start(chat.id, chat_title(chat))
    except (CircleAlreadySeen, ValueError, RuntimeError) as exc:
        logger.warning("Secret Santa start failed in chat=%s: %s", chat.id, exc)
        await update.message.reply_text(str(exc))
        return
    logger.info("Secret Santa started: chat=%s participant_count=%s circle_hash=%s", chat.id, len(session.participants), session.circle.hash[:12])
    await update.message.reply_text(f"Secret Santa assignments are done for {len(session.participants)} participants! Use /get_secret_santa privately with the bot.")


async def new_secret_santa(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await is_group_admin(update, context):
        return
    service: SecretSantaService = context.application.bot_data["service"]
    chat = update.effective_chat
    logger.info("/new_secret_santa requested by user=%s in chat=%s", update.effective_user.id, chat.id)
    try:
        session = service.start_new(chat.id, chat_title(chat))
    except (CircleAlreadySeen, ValueError, RuntimeError) as exc:
        logger.warning("New Secret Santa session failed in chat=%s: %s", chat.id, exc)
        await update.message.reply_text(str(exc))
        return
    logger.info("New Secret Santa started: chat=%s participant_count=%s circle_hash=%s", chat.id, len(session.participants), session.circle.hash[:12])
    await update.message.reply_text(f"A new Secret Santa circle has been created for {len(session.participants)} participants without repeating a previous circle.")


async def block_circle(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await is_group_admin(update, context):
        return
    chat = update.effective_chat
    service: SecretSantaService = context.application.bot_data["service"]
    session = service.get_session(chat.id, chat_title(chat))
    if session.started:
        await update.message.reply_text("The draw has already started. Block the historical circle before /start_secret_santa.")
        return
    requested, users = resolve_participants(session, context.args)
    if not requested:
        await update.message.reply_text("Usage: /block_circle 337113480 1104982891 ... or /block_circle poppas17, Riccardo Carbone, ...")
        return
    missing = [value for value, user in zip(requested, users) if user is None]
    if missing:
        await update.message.reply_text(f"These users have not joined or have no matching username: {', '.join(missing)}")
        return
    try:
        session = service.block_circle(chat.id, users, chat_title(chat))
    except ValueError as exc:
        await update.message.reply_text(str(exc))
        return
    logger.info("Historical circle blocked: chat=%s circle_hash=%s", chat.id, session.history[-1].circle_hash[:12])
    await update.message.reply_text("That historical circle has been saved and will not be used in future draws.")


async def block_pair(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await is_group_admin(update, context):
        return
    chat = update.effective_chat
    service: SecretSantaService = context.application.bot_data["service"]
    session = service.get_session(chat.id, chat_title(chat))
    if session.started:
        await update.message.reply_text("The draw has already started. Block pairs before /start_secret_santa.")
        return
    requested, users = resolve_participants(session, context.args)
    if len(requested) != 2 or any(user is None for user in users):
        await update.message.reply_text("Usage: /block_pair user_id user_id (IDs, usernames, or display names)")
        return
    try:
        session = service.block_pair(chat.id, users[0], users[1], chat_title(chat))
    except ValueError as exc:
        await update.message.reply_text(str(exc))
        return
    logger.info("Blocked pair: chat=%s users=%s", chat.id, requested)
    await update.message.reply_text(f"Blocked {users[0].display_name} and {users[1].display_name} from gifting to each other.")


async def list_participants(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await is_group_admin(update, context):
        return
    service: SecretSantaService = context.application.bot_data["service"]
    participants = service.participants(update.effective_chat.id, chat_title(update.effective_chat))
    if not participants:
        await update.message.reply_text("No one has joined yet. Ask participants to use /join.")
        return
    lines = [f"{user.id} — @{user.username}" if user.username else f"{user.id} — {user.display_name}" for user in participants]
    await update.message.reply_text("Registered participants:\n" + "\n".join(lines))


async def get_secret_santa(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    service: SecretSantaService = context.application.bot_data["service"]
    user = update.effective_user
    logger.info("/get_secret_santa requested by user=%s chat=%s", user.id, update.effective_chat.id)
    if update.effective_chat.type != "private":
        session = service.get_session(update.effective_chat.id, chat_title(update.effective_chat))
        if session is None or not session.started:
            await update.message.reply_text("The Secret Santa hasn’t been started yet.")
            return
        if user.id not in session.circle.assignment_map:
            await update.message.reply_text("You are not a participant in this Secret Santa.")
            return
        try:
            session = service.update_user(session.chat_id, telegram_user(user))
            await service.deliver_assignment(session, user.id)
        except TelegramError:
            logger.warning("Could not send private assignment to user=%s; private chat may not be started", user.id)
            await update.message.reply_text("Please start a private chat with me first, then use /get_secret_santa there.")
            return
        except ValueError as exc:
            logger.warning("Assignment delivery failed for user=%s chat=%s: %s", user.id, session.chat_id, exc)
            await update.message.reply_text(str(exc))
            return
        await update.message.reply_text("I sent your assignment in a private message.")
        logger.info("Group assignment request delivered privately: user=%s session_chat=%s", user.id, session.chat_id)
        return

    sessions = service.get_sessions_for_user(user.id)
    if context.args:
        requested_group = " ".join(context.args).strip().casefold()
        sessions = [
            session for session in sessions
            if requested_group == str(session.chat_id) or requested_group == " ".join(session.group.title.split()).casefold()
        ]
        if not sessions:
            await update.message.reply_text("No active Secret Santa session matches that group title or ID.")
            return
    session = sessions[0] if sessions else None
    if session is None or not session.started:
        await update.message.reply_text("The Secret Santa hasn’t been started yet. Ask the group admin to run /start_secret_santa.")
        return
    if user.id not in session.circle.assignment_map:
        await update.message.reply_text("You are not a participant in this Secret Santa.")
        return
    try:
        session = service.update_user(session.chat_id, telegram_user(user))
        await service.deliver_assignment(session, user.id)
    except TelegramError:
        logger.warning("Could not send private assignment to user=%s", user.id)
        await update.message.reply_text("I could not send the assignment. Please try again later.")
        return
    except ValueError as exc:
        logger.warning("Assignment delivery failed for user=%s chat=%s: %s", user.id, session.chat_id, exc)
        await update.message.reply_text(str(exc))
        return
    logger.info("Assignment delivered privately: user=%s session_chat=%s message_key=%s", user.id, session.chat_id, MessageKey.GET_SECRET_SANTA.value)


async def show_circle(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await is_group_admin(update, context):
        return
    store: JsonSessionStore = context.application.bot_data["store"]
    args = [argument.lower() for argument in context.args]
    logger.info("/show_circle requested by user=%s in chat=%s args=%s", update.effective_user.id, update.effective_chat.id, args)
    if not args:
        await update.message.reply_text(f"showCircle is currently {'on' if store.show_circle else 'off'}. Use /show_circle on or /show_circle off.")
        return
    if args[0] not in {"on", "off"}:
        await update.message.reply_text("Use /show_circle on or /show_circle off.")
        return
    store.set_show_circle(args[0] == "on")
    session = context.application.bot_data["service"].get_session(update.effective_chat.id, chat_title(update.effective_chat))
    store.save(session)
    await update.message.reply_text(f"showCircle is now {'on' if store.show_circle else 'off'}.")
    logger.info("showCircle changed: chat=%s enabled=%s", update.effective_chat.id, store.show_circle)


def main() -> None:
    if not TOKEN:
        raise RuntimeError("Set TELEGRAM_BOT_TOKEN before starting the bot.")
    store = JsonSessionStore(ASSIGNMENTS_FILENAME, show_circle=SHOW_CIRCLE)
    application = ApplicationBuilder().token(TOKEN).post_init(configure_bot_commands).build()
    sender = TelegramMessageSender(application.bot)
    service = SecretSantaService(store, sender)
    application.bot_data.update({"store": store, "service": service})
    logger.info("Starting Secret Santa bot: assignments_file=%s showCircle=%s log_level=%s", ASSIGNMENTS_FILENAME, SHOW_CIRCLE, LOG_LEVEL)
    application.add_handler(MessageHandler(filters.ALL, log_incoming_message), group=-1)
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler(BotCommand.JOIN.value, join_secret_santa))
    application.add_handler(CommandHandler(BotCommand.START.value, start_secret_santa))
    application.add_handler(CommandHandler(BotCommand.NEW.value, new_secret_santa))
    application.add_handler(CommandHandler(BotCommand.BLOCK_CIRCLE.value, block_circle))
    application.add_handler(CommandHandler(BotCommand.BLOCK_PAIR.value, block_pair))
    application.add_handler(CommandHandler(BotCommand.PARTICIPANTS.value, list_participants))
    application.add_handler(CommandHandler(BotCommand.GET.value, get_secret_santa))
    application.add_handler(CommandHandler(BotCommand.SHOW_CIRCLE.value, show_circle))
    print("Bot is running...")
    application.run_polling()


async def configure_bot_commands(application) -> None:
    await application.bot.set_my_commands([
        TelegramBotCommand("help", "show available commands"),
        TelegramBotCommand(BotCommand.JOIN.value, "join the upcoming draw"),
        TelegramBotCommand(BotCommand.START.value, "start the draw (admin)"),
        TelegramBotCommand(BotCommand.NEW.value, "create a new draw (admin)"),
        TelegramBotCommand(BotCommand.PARTICIPANTS.value, "list participants (admin)"),
        TelegramBotCommand(BotCommand.BLOCK_CIRCLE.value, "block a historical circle (admin)"),
        TelegramBotCommand(BotCommand.BLOCK_PAIR.value, "block a gifting pair (admin)"),
        TelegramBotCommand(BotCommand.GET.value, "receive your assignment"),
        TelegramBotCommand(BotCommand.SHOW_CIRCLE.value, "toggle debug output (admin)"),
    ])


if __name__ == "__main__":
    main()
