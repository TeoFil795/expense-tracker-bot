import os, asyncio, csv
from datetime import datetime
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, MessageHandler, CommandHandler, CallbackQueryHandler, ContextTypes, filters
from agent_expense import ExpenseClassifierAgent
from sheets_tool import log_expense


print("✅ Bot avviato, in ascolto su Telegram...")

load_dotenv()
agent = ExpenseClassifierAgent()
pending = {}

# === Percorso del file di log feedback ===
FEEDBACK_FILE = "feedback_log.csv"
if not os.path.exists(FEEDBACK_FILE):
    with open(FEEDBACK_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "timestamp", "user_id", "feedback",
            "descrizione", "categoria", "importo",
            "merchant", "confidence"
        ])

# === Handlers Telegram ===
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Ciao! Inviami una spesa (es. 'Cena sushi 38.50 da Kyoto')."
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    uid = update.effective_user.id

    if uid in pending:
        await handle_confirmation(update, text)
        return

    result = agent.classify(text)
    if "errore" in result:
        await update.message.reply_text("Non ho ricevuto un JSON valido dal classificatore.")
        return

    pending[uid] = result
    msg = (
        f"Descrizione: {result.get('descrizione','N/D')}\n"
        f"Categoria: {result.get('categoria','N/D')}\n"
        f"Importo: {result.get('importo','N/D')}\n"
        f"Merchant: {result.get('merchant','N/D')}\n"
        f"Confidence: {result.get('confidence','N/D')}\n"
        "Ho catalogato bene la spesa? (sì/no)"
    )
    await update.message.reply_text(msg)

from sheets_tool import log_expense, get_existing_categories

user_correction = {}  # nuovo dizionario: user_id -> dati da correggere

async def handle_confirmation(update: Update, text: str):
    uid = update.effective_user.id
    ans = text.lower().strip()
    data = pending.get(uid)
    if not data:
        return

    # --- Caso risposta SÌ ---
    if ans in {"sì", "si", "yes"}:
        log_expense(data)
        await update.message.reply_text("Spesa registrata ✅")
        pending.pop(uid, None)
        return

    # --- Caso risposta NO ---
    if ans in {"no", "n"}:
        cats = get_existing_categories()
        if not cats:
            await update.message.reply_text("Nessuna categoria trovata nel foglio.")
            return

        # costruiamo una lista di liste corretta
        keyboard = []
        temp_row = []
        for i, c in enumerate(cats, start=1):
            temp_row.append(InlineKeyboardButton(text=c, callback_data=f"cat:{c}"))
            if i % 3 == 0:
                keyboard.append(temp_row)
                temp_row = []
        if temp_row:
            keyboard.append(temp_row)

        # controllo finale: deve essere lista di liste
        if not all(isinstance(r, list) for r in keyboard):
            keyboard = [[InlineKeyboardButton(text=c, callback_data=f"cat:{c}")] for c in cats]

        reply_markup = InlineKeyboardMarkup(inline_keyboard=keyboard)
        user_correction[uid] = data
        await update.message.reply_text(
            "Seleziona una categoria per questa spesa:",
            reply_markup=reply_markup,
        )
        return

    # Se l'utente risponde dopo aver visto la lista categorie
    if uid in user_correction:
        corrected = user_correction.pop(uid)
        corrected["categoria"] = ans
        log_expense(corrected)
        await update.message.reply_text(f"Spesa registrata come '{ans}' ✅")
        pending.pop(uid, None)
        return

    # Se nessun contesto riconosciuto
    try:
        await update.message.reply_text("Rispondi con 'sì' o 'no'.")
    except AttributeError:
        pass

    pending.pop(uid, None)

async def handle_category_choice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()  # rimuove il "loading"
    uid = query.from_user.id

    if uid not in user_correction:
        await query.edit_message_text("Sessione scaduta o non valida.")
        return

    categoria_scelta = query.data.replace("cat:", "")
    corrected = user_correction.pop(uid)
    corrected["categoria"] = categoria_scelta

    log_expense(corrected)
    await query.edit_message_text(f"Spesa registrata come '{categoria_scelta}' ✅")
    pending.pop(uid, None)

# === Main loop ===
async def main():
    app = ApplicationBuilder().token(os.getenv("TELEGRAM_BOT_TOKEN")).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(CallbackQueryHandler(handle_category_choice))  # <--- questa riga
    await app.run_polling()


if __name__ == "__main__":
    import nest_asyncio
    nest_asyncio.apply()
    asyncio.run(main())
