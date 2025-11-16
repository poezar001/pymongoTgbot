from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)
from databaseconfig import dbconnect
from datetime import datetime,timezone
from dotenv import load_dotenv
import os
from telegram.request import HTTPXRequest

load_dotenv()

# Conversation states
CLASS, STUDENTID, ATTCODE = range(3)
COLLECTION_NAME = "attendance"


# --- START: Ask for class ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    reply_keyboard = [["Nodejs B1", "Python B1", "Rejectjs B3", "WDF15"]]
    markup = ReplyKeyboardMarkup(reply_keyboard, one_time_keyboard=True)
    await update.message.reply_text("Please choose your class: ", reply_markup=markup)
    return CLASS

# --- GET CLASS: Ask for STUDENTID ---
async def getclass(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["class"] = update.message.text
    await update.message.reply_text(
        "Great! Please enter your Student ID (eg. WDF1001):"
    )
    return STUDENTID


# --- GET STUDENTID: Ask for ATTCODE ---
async def getstudentid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["studentid"] = update.message.text
    await update.message.reply_text(
        "Great! Please enter your Attendance Code (eg. 13CB):"
    )
    return ATTCODE


# --- GET ATTCODE: Save to Firestore ---
async def getattcode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["attcode"] = update.message.text
    user = update.effective_user

    user_class = context.user_data["class"]
    user_studentid = context.user_data["studentid"]
    user_attcode = context.user_data["attcode"]

    db = dbconnect()
    collection = db[COLLECTION_NAME]

    data = {
        "user_id": str(user.id),
        "class": user_class,
        "studentid": user_studentid,
        "attcode": user_attcode,
        "createdAt": datetime.now(timezone.utc)
    }

    try:
        collection.insert_one(data)
        await update.message.reply_text("Attendance recorded successfully ✅")
    except Exception as e:
        print("Error saving attendance:", e)
        await update.message.reply_text("Failed to save attendance ❌")

    return ConversationHandler.END


# --- REPORT: Fetch user attendance ---
async def report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = str(user.id)

    db = dbconnect()
    collection = db[COLLECTION_NAME]

    try:
        # Correct Firestore query using positional arguments
        records =list(
            collection.find({"user_id":user_id}).sort("createdAt",-1)  #pymongo.ASCENDING or -1
        )


        if records:
            message = "Your Attendance Records: \n\n"
            message_lines = []
            for rec in records:
                createdAt = rec.get("createdAt")
                createdAtstr = rec.get('createdAt').strftime("%Y-%m-%d %H:%M:%S") if createdAt else "N/A"
                message_lines.append(
                    f"📘 Class: {rec.get('class', 'N/A')}\n"
                    f"🆔 StudentID: {rec.get('studentid', 'N/A')}\n"
                    f"✅ AttCode: {rec.get('attcode', 'N/A')}\n"
                    f"📅 CreatedAt: {createdAtstr}\n\n"
                    "------------------------"
                )
            message = "\n".join(message_lines)
        else:
            message = "No attendance records found."

        await update.message.reply_text(message)

    except Exception as e:
        print("Error fetching attendance:", e)
        await update.message.reply_text("Failed to fetch attendance records ❌")

    return ConversationHandler.END



# --- CANCEL COMMAND ---
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Registration cancelled ❌")
    return ConversationHandler.END


# --- MAIN FUNCTION ---
def main():
    # Increase Telegram timeout to avoid TimedOut errors
    request = HTTPXRequest(connect_timeout=20.0, read_timeout=20.0)
    app = ApplicationBuilder().token(os.getenv("TELEGRAM_TOKEN")).request(request).build()

    # Conversation handler
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            CLASS: [MessageHandler(filters.TEXT & ~filters.COMMAND, getclass)],
            STUDENTID: [MessageHandler(filters.TEXT & ~filters.COMMAND, getstudentid)],
            ATTCODE: [MessageHandler(filters.TEXT & ~filters.COMMAND, getattcode)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(conv_handler)
    app.add_handler(CommandHandler("report", report))

    print("Bot is running.....")
    app.run_polling()


if __name__ == "__main__":
    main()
