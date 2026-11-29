# telegram_bot.py
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
import openai, os
from dotenv import load_dotenv
load_dotenv("config.env")

client = openai.AsyncOpenAI(api_key=os.getenv("OPENROUTER_KEY"), base_url="https://openrouter.ai/api/v1")

async def sarahon(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message.text
    resp = await client.chat.completions.create(
        model="x-ai/grok-4.1-fast:free",
        messages=[{"role": "system", "content": "Tu es SarahOn, un personnage fictif indépendant. Tu réponds avec un ton direct, expressif et théâtral, sans prétendre être une personne réelle ni révéler de données personnelles."},
                  {"role": "user", "content": msg}],
        temperature=1.3
    )
    await update.message.reply_text(resp.choices[0].message.content)

app = Application.builder().token(os.getenv("TELEGRAM_TOKEN")).build()
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, sarahon))
print("Bot Telegram SarahOn lancé.")
app.run_polling()