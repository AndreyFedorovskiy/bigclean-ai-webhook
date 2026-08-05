from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import os

from business_author import generate_masterpiece

app = Flask(__name__)
CORS(app)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")  # API-ключ через переменные окружения


def _text_response(text, status=200):
    """Оборачивает текст в формат ответа BotHelp."""
    return jsonify({"messages": [{"type": "text", "text": text}]}), status

@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.json
    user_message = data.get('message', '')

    if not OPENAI_API_KEY:
        return jsonify({
            "messages": [
                {
                    "type": "text",
                    "text": "⚠️ Не настроен ключ доступа к ChatGPT. Обратитесь к администратору."
                }
            ]
        }), 500

    payload = {
        "model": "gpt-4",
        "messages": [
            {"role": "system", "content": "Ты вежливый, дружелюбный менеджер клининговой компании BIGclean. Отвечай тепло, понятно и по-человечески. Не выдавай, что ты бот."},
            {"role": "user", "content": user_message}
        ],
        "temperature": 0.7
    }

    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json"
    }

    response = requests.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload)

    if response.status_code == 200:
        gpt_reply = response.json()['choices'][0]['message']['content']
        return jsonify({
            "messages": [
                {
                    "type": "text",
                    "text": gpt_reply.strip()
                }
            ]
        })
    else:
        print("Ошибка GPT:", response.text)
        return jsonify({
            "messages": [
                {
                    "type": "text",
                    "text": "Извините, произошла ошибка. Пожалуйста, попробуйте позже."
                }
            ]
        }), 500

@app.route('/webhook/business-author', methods=['POST'])
def business_author():
    """ИИ-агент «Автор Бизнес-Литературы»: пишет оригинальные шедевры."""
    data = request.json or {}
    user_message = data.get('message', '')

    if not OPENAI_API_KEY:
        return _text_response(
            "⚠️ Не настроен ключ доступа к модели. Обратитесь к администратору.",
            500,
        )

    if not user_message.strip():
        return _text_response(
            "Напишите тему, аудиторию и формат — и я создам для вас "
            "оригинальный бизнес-текст уровня мирового бестселлера."
        )

    reply, status = generate_masterpiece(user_message, OPENAI_API_KEY)
    return _text_response(reply, status)


if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)