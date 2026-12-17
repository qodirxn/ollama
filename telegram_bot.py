
import asyncio
import json
import os
from datetime import date
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)


MODEL = "qwen2.5:3b"
OLLAMA_URL = "http://localhost:11434/api/chat"
BOT_TOKEN = "8410063866:AAH0DdimSe703AG2b8-dlKHxWG0VSuuFOTs"

if not BOT_TOKEN:
    raise RuntimeError("TELEGRAM_BOT_TOKEN muhit o‘zgaruvchisi o‘rnatilmagan.")

SYSTEM_MESSAGE = {
    "role": "system",
    "content": (
        f"Bugungi sana: {date.today().isoformat()}. "
        "Sen foydali yordamchisan. Faqat o‘zbek tilida, lotin yozuvida javob ber. "
        "Qisqa va tushunarli yoz. Bilmagan narsangni to‘qib chiqarmay, "
        "bilmasligingni ayt."
    ),
}

# Suhbat tarixi bot ishlayotgan paytda xotirada saqlanadi.
histories: dict[int, list[dict[str, str]]] = {}


def ask_ollama(messages: list[dict[str, str]]) -> str:
    """Xabarlarni mahalliy Ollama modeliga yuboradi."""
    body = json.dumps({
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0.3, "num_predict": 300},
    }).encode("utf-8")

    request = Request(
        OLLAMA_URL,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=180) as response:
            result = json.load(response)
    except HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Ollama xatosi ({error.code}): {details}") from error
    except URLError as error:
        raise RuntimeError(
            "Ollama'ga ulanib bo‘lmadi. Ollama ishlayotganini tekshiring."
        ) from error
    except TimeoutError as error:
        raise RuntimeError("Ollama javobi kutilganidan uzoq davom etdi.") from error
    except json.JSONDecodeError as error:
        raise RuntimeError("Ollama noto‘g‘ri javob qaytardi.") from error

    answer = result.get("message", {}).get("content")
    if not answer:
        raise RuntimeError("Ollama javob matnini qaytarmadi.")

    return answer


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        await update.message.reply_text(
            "Salom! Men mahalliy Ollama modeli bilan ishlayman. "
            "/reset buyrug‘i suhbat tarixini tozalaydi."
        )


async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user and update.message:
        histories.pop(update.effective_user.id, None)
        await update.message.reply_text("Suhbat tarixi tozalandi.")


async def reply_to_user(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    if not update.message or not update.effective_user or not update.message.text:
        return

    user_id = update.effective_user.id
    user_message = {"role": "user", "content": update.message.text}
    previous_messages = histories.get(user_id, [])

    messages = [SYSTEM_MESSAGE, *previous_messages[-10:], user_message]

    try:
        answer = await asyncio.to_thread(ask_ollama, messages)
    except RuntimeError as error:
        await update.message.reply_text(f"Xatolik: {error}")
        return

    histories[user_id] = (
        previous_messages + [user_message, {"role": "assistant", "content": answer}]
    )[-10:]

    await update.message.reply_text(answer)


def main() -> None:
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, reply_to_user))

    print(f"Telegram bot ishga tushdi; model: {MODEL}")
    app.run_polling()


if __name__ == "__main__":
    main()

# ### 4. Tokenni xavfsiz kiriting va botni ishga tushiring

# Terminalingiz `zsh` bo‘lgani uchun tokenni ekranga chiqarmasdan kiriting:

# ```bash
# read -s "TELEGRAM_BOT_TOKEN?BotFather tokenini kiriting: "
# export TELEGRAM_BOT_TOKEN
# echo
# python telegram_bot.py
# ```

# Ollama ham ishlayotgan bo‘lishi kerak. Botni to‘xtatish uchun `Ctrl+C` bosing.