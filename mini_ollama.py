from datetime import date
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


MODEL = "qwen2.5:3b"
API_URL = "http://localhost:11434/api/chat"

SYSTEM_MESSAGE = {
    "role": "system",
    "content": (
        f"Bugungi sana: {date.today().isoformat()}. "
        "Sen foydali yordamchisan. Faqat o‘zbek tilida, lotin yozuvida javob ber. "
        "Qisqa, aniq va tushunarli yoz. Bilmagan narsangni to‘qib chiqarmay, "
        "bilmasligingni ayt."
    ),
}


def ask_ollama(messages):
    """Xabarlarni mahalliy Ollama modeliga yuborib, javobni qaytaradi."""
    payload = json.dumps({
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0.3},
    }).encode("utf-8")

    request = Request(
        API_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=180) as response:
            result = json.load(response)
    except HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Ollama server xatosi ({error.code}): {details}"
        ) from error
    except URLError as error:
        raise RuntimeError(
            "Ollama'ga ulanib bo‘lmadi. Ollama ishga tushganini tekshiring."
        ) from error
    except TimeoutError as error:
        raise RuntimeError(
            "Model javob berishga juda ko‘p vaqt sarfladi. Qayta urinib ko‘ring."
        ) from error
    except json.JSONDecodeError as error:
        raise RuntimeError("Ollama'dan noto‘g‘ri javob keldi.") from error

    answer = result.get("message", {}).get("content")
    if not answer:
        raise RuntimeError("Ollama javob matnini qaytarmadi.")

    return answer


def main():
    conversation = []

    print(f"Model: {MODEL}")
    print("Savol yozing. Buyruqlar: /clear — suhbatni tozalash, /exit — chiqish.")

    while True:
        try:
            user_text = input("\nSiz: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nDastur yakunlandi.")
            break

        if not user_text:
            continue

        if user_text.lower() == "/exit":
            print("Xayr!")
            break

        if user_text.lower() == "/clear":
            conversation.clear()
            print("Suhbat tarixi tozalandi.")
            continue

        conversation.append({"role": "user", "content": user_text})

        # Oxirgi bir necha xabarni saqlab, suhbat kontekstini cheklaymiz.
        messages = [SYSTEM_MESSAGE] + conversation[-10:]

        try:
            answer = ask_ollama(messages)
        except RuntimeError as error:
            print(f"\nXatolik: {error}")
            conversation.pop()  # Javob olinmagan savolni tarixdan olib tashlaydi.
            continue

        print(f"\nOllama: {answer}")
        conversation.append({"role": "assistant", "content": answer})


if __name__ == "__main__":
    main()
