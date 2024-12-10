import random
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

# Replace 'YOUR_TELEGRAM_BOT_TOKEN' with your actual bot token
TOKEN = 'YOUR_TELEGRAM_BOT_TOKEN'

assignments = {}  # Stores the circular Secret Santa assignments
participants = []  # Populates with group members
started = False # Avoids shuffling the participants continuously, just does it once

async def fetch_group_members(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat = update.effective_chat

    # Ensure the command is issued in a group chat
    if not chat or chat.type not in ["group", "supergroup"]:
        await update.message.reply_text("This command can only be used in a group.")
        return

    # Fetch chat members (requires bot to be admin)
    bot = await context.bot.get_chat_member(chat.id, context.bot.id)
    if bot.status not in ["administrator", "creator"]:
        await update.message.reply_text("I need to be an admin to fetch group members.")
        return

    # Retrieve all group members
    members = await context.bot.get_chat_administrators(chat.id)  # Await the coroutine
    filtered_members = [member.user for member in members if not member.user.is_bot]

    global participants
    participants = filtered_members
    
    print("Members ", members)
    members_list = "\n".join(
        f"{p.username if p.username else p.first_name + " " + p.last_name if p.last_name else p.first_name}" for p in participants
    )
    await update.message.reply_text(f"Fetched {len(participants)} group members.\n" + members_list)


async def start_secret_santa(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    global started
    if not started: 
        chat = update.effective_chat

        if not chat or chat.type not in ["group", "supergroup"]:
            await update.message.reply_text("This command can only be used in a group.")
            return

        global participants, assignments

        if not participants:
            await update.message.reply_text("No participants found. Please fetch members first using /fetch_members.")
            return

        # Shuffle participants and create circular assignments
        shuffled_participants = random.sample(participants, len(participants))
        assignments = {shuffled_participants[i].id: shuffled_participants[(i + 1) % len(shuffled_participants)].id
                    for i in range(len(shuffled_participants))}

        started = True
        await update.message.reply_text("Secret Santa assignments are done! Use command /get_secret_santa in this group or privately with the bot to receive your secret santa.")
    else: 
        await update.message.reply_text("Secret Santa assignments were already done! Quel che é fatto é fatto.")

async def getSecretSanta(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user

    if not assignments:
        await update.message.reply_text("The Secret Santa hasn’t been started yet. Please ask the admin to run /start_secret_santa.")
        return

    if user.id not in assignments:
        await update.message.reply_text("You are not a participant in this Secret Santa.")
        return

    # Get the recipient assigned to the user
    recipient_id = assignments[user.id]
    recipient = next((p for p in participants if p.id == recipient_id), None)
    
    additionalText = ""
    if user.username == "stoezz":
        additionalText = "NON PUOI REGALARE UN PUTTO QUEST'ANNO"

    if recipient:
        secretSantaName = recipient.username if (recipient.username) else (recipient.first_name + " " + recipient.last_name if recipient.last_name else recipient.first_name)
        await context.bot.send_message(
            chat_id=user.id,
            text=f"Ciao merdone {user.first_name}, Il tuo secret santa per quest'anno é quello stupido di {secretSantaName} 🎅!\n" + additionalText
        )
    else:
        await context.bot.send_message(
            chat_id=user.id,
            text="Error finding your assigned recipient. Please contact the admin."
        )
        

async def assignments_list(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user.username
    if user != "poppas17":  # Change "YourAdminUsername" to your Telegram username
        await update.message.reply_text("You are not authorized to view the assignments.")
        return

    assignment_text = "\n".join(
        f"{p.username if p.username else p.first_name + " " + p.last_name} -> {next((r.username for r in participants if r.id == assignments[p.id]), 'Unknown')}"
        for p in participants
    )
    await update.message.reply_text(f"Secret Santa Assignments:\n{assignment_text}")

def main():
    # Initialize bot application
    app = ApplicationBuilder().token(TOKEN).build()

    # Set up handlers
    app.add_handler(CommandHandler("fetch_members", fetch_group_members))
    app.add_handler(CommandHandler("start_secret_santa", start_secret_santa))
    app.add_handler(CommandHandler("get_secret_santa", getSecretSanta))
    app.add_handler(CommandHandler("assignments", assignments_list))

    # Run the bot
    print("Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
