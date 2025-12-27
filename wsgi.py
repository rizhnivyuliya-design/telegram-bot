from flask import Flask, jsonify
import threading
import os
import sys

app = Flask(__name__)

# Добавьте путь к вашему main.py
sys.path.append(os.path.dirname(os.path.abspath(__file__)))


@app.route('/')
def home():
    return jsonify({"status": "running", "service": "Telegram Bot"})


@app.route('/health')
def health():
    return jsonify({"status": "healthy"}), 200


@app.route('/ping')
def ping():
    return "pong", 200


def run_bot():
    """Запуск бота в отдельном потоке"""
    try:
        # Импортируем и запускаем бота
        from main import main
        main()
    except Exception as e:
        print(f"❌ Error in bot: {e}")


if __name__ == "__main__":
    # Запускаем бот в отдельном потоке
    bot_thread = threading.Thread(target=run_bot, daemon=True)
    bot_thread.start()

    # Запускаем Flask сервер
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)