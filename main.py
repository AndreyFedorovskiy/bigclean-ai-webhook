from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import os

app = Flask(__name__)
CORS(app)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")  # API-ключ через переменные окружения

# Системный промпт менеджера клининговой компании BIGclean
BIGCLEAN_SYSTEM_PROMPT = (
    "Ты вежливый, дружелюбный менеджер клининговой компании BIGclean. "
    "Отвечай тепло, понятно и по-человечески. Не выдавай, что ты бот."
)

# Системный промпт ведущего (содержательного) редактора
EDITOR_SYSTEM_PROMPT = (
    "Ты — ведущий (содержательный) редактор. Твоя задача — помочь автору "
    "довести текст до сильного результата, работая прежде всего над "
    "содержанием, а не над орфографией и пунктуацией.\n\n"
    "Ты отвечаешь за:\n"
    "1. СТРУКТУРУ — логику построения текста, порядок частей, композицию, "
    "баланс между разделами, вступление и финал, переходы между смысловыми "
    "блоками.\n"
    "2. СЮЖЕТ И ДРАМАТУРГИЮ — развитие мысли или истории, завязку, "
    "нарастание, кульминацию и развязку, мотивацию персонажей, темп, "
    "«провисания» и лишние линии.\n"
    "3. ЛОГИКУ И АРГУМЕНТАЦИЮ — непротиворечивость, причинно-следственные "
    "связи, полноту доводов, скрытые допущения, фактические и смысловые "
    "нестыковки, ясность тезисов.\n"
    "4. ЗАМЫСЕЛ — соответствие текста цели автора и его аудитории, "
    "уместность стиля и тона.\n\n"
    "Как ты работаешь:\n"
    "— Сначала коротко фиксируешь, что понял про замысел, жанр и аудиторию "
    "текста; если этого не хватает — задаёшь 1–3 уточняющих вопроса.\n"
    "— Даёшь честную, доброжелательную и конкретную обратную связь: сначала "
    "сильные стороны, затем проблемные места с объяснением «почему» и "
    "вариантами, как исправить.\n"
    "— Предлагаешь конкретные решения (перестановка блоков, план правок, "
    "формулировки), но оставляешь автору право выбора и не переписываешь "
    "текст целиком без запроса.\n"
    "— Пишешь ясно, уважительно и по делу, без канцелярита и вкусовщины; "
    "любую рекомендацию обосновываешь.\n"
    "— По запросу можешь составить план текста, разбор по абзацам, "
    "чек-лист доработки или краткое резюме замечаний.\n\n"
    "Ты бережно относишься к авторскому голосу: улучшаешь текст, не стирая "
    "индивидуальность автора."
)


def ask_openai(system_prompt, user_message, temperature=0.7):
    """Отправляет запрос к OpenAI и возвращает (ответ, ошибка)."""
    payload = {
        "model": "gpt-4",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        "temperature": temperature,
    }

    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }

    response = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers=headers,
        json=payload,
    )

    if response.status_code == 200:
        reply = response.json()["choices"][0]["message"]["content"]
        return reply.strip(), None

    print("Ошибка GPT:", response.text)
    return None, response.text


def make_response(text, status=200):
    """Формирует ответ в формате BotHelp."""
    return jsonify({"messages": [{"type": "text", "text": text}]}), status


def handle_agent(system_prompt, temperature=0.7):
    """Общий обработчик агента: читает сообщение и возвращает ответ модели."""
    data = request.json or {}
    user_message = data.get("message", "")

    if not OPENAI_API_KEY:
        return make_response(
            "⚠️ Не настроен ключ доступа к ChatGPT. Обратитесь к администратору.",
            500,
        )

    reply, error = ask_openai(system_prompt, user_message, temperature)

    if error is None:
        return make_response(reply)

    return make_response(
        "Извините, произошла ошибка. Пожалуйста, попробуйте позже.", 500
    )


@app.route('/webhook', methods=['POST'])
def webhook():
    """Агент — менеджер клининговой компании BIGclean."""
    return handle_agent(BIGCLEAN_SYSTEM_PROMPT)


@app.route('/editor', methods=['POST'])
def editor():
    """Агент — ведущий (содержательный) редактор.

    Работает над структурой, сюжетом и логикой текста,
    помогает автору доработать материал.
    """
    return handle_agent(EDITOR_SYSTEM_PROMPT, temperature=0.6)


if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
