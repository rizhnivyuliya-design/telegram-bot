import os
import sys

# Проверка для Railway
if os.getenv('RAILWAY_STATIC_URL'):
    print("🚀 Running on Railway...")
    # Увеличиваем таймауты
    REQUEST_TIMEOUT = 60
else:
    print("💻 Running locally...")
    REQUEST_TIMEOUT = 30
import os
import json
import socket
import requests
import xml.etree.ElementTree as ET
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, CallbackContext
from telegram.error import TimedOut, NetworkError
from dotenv import load_dotenv
import feedparser
import random
from datetime import datetime, timedelta

# Загружаем переменные окружения из файла .env
load_dotenv()

# Получаем токены из переменных окружения
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TWOGIS_KEY = os.getenv("TWOGIS_KEY", "ваш_ключ_2gis_здесь")

# Состояния пользователя для обработки ввода
USER_STATES = {}

# Файл для хранения списков дел
TODO_FILE = "todo_lists.json"

# База данных с погодой для популярных городов
WEATHER_DATABASE = {
    # Россия
    'москва': {'температура': (-5, 2), 'погода': ['❄️ Снег', '☁️ Облачно', '⛅ Малооблачно'], 'ветер': (1, 4)},
    'санкт-петербург': {'температура': (-3, 3), 'погода': ['🌧️ Дождь', '☁️ Облачно', '🌫️ Туман'], 'ветер': (2, 5)},
    'новосибирск': {'температура': (-12, -8), 'погода': ['❄️ Снег', '☁️ Облачно', '🌨️ Метель'], 'ветер': (3, 6)},
    'екатеринбург': {'температура': (-10, -4), 'погода': ['❄️ Снег', '☁️ Облачно', '⛅ Малооблачно'], 'ветер': (2, 5)},
    'казань': {'температура': (-7, -1), 'погода': ['☁️ Облачно', '❄️ Снег', '🌫️ Туман'], 'ветер': (1, 3)},
    'нижний новгород': {'температура': (-6, 0), 'погода': ['☁️ Облачно', '❄️ Снегопад', '⛅ Переменная облачность'],
                        'ветер': (2, 4)},
    'челябинск': {'температура': (-11, -6), 'погода': ['❄️ Снег', '☁️ Облачно', '🌨️ Поземок'], 'ветер': (3, 7)},
    'омск': {'температура': (-13, -9), 'погода': ['❄️ Снег', '☁️ Пасмурно', '🌨️ Вьюга'], 'ветер': (4, 8)},
    'самара': {'температура': (-5, 1), 'погода': ['☁️ Облачно', '❄️ Снег', '⛅ Ясно'], 'ветер': (1, 3)},
    'ростов-на-дону': {'температура': (-1, 4), 'погода': ['⛅ Малооблачно', '☀️ Солнечно', '☁️ Облачно'],
                       'ветер': (2, 5)},
    'уфа': {'температура': (-8, -3), 'погода': ['❄️ Снег', '☁️ Облачно', '🌫️ Изморозь'], 'ветер': (1, 4)},
    'красноярск': {'температура': (-15, -10), 'погода': ['❄️ Сильный снег', '☁️ Пасмурно', '🌨️ Метель'],
                   ' ветер': (5, 9)},
    'пермь': {'температура': (-9, -4), 'погода': ['❄️ Снег', '☁️ Облачно', '🌫️ Снегопад'], 'ветер': (2, 5)},
    'волгоград': {'температура': (-2, 3), 'погода': ['⛅ Переменная облачность', '☀️ Ясно', '☁️ Облачно'],
                  'ветер': (3, 6)},
    'воронеж': {'температура': (-4, 1), 'погода': ['☁️ Облачно', '❄️ Снег', '⛅ Малооблачно'], 'ветер': (2, 4)},

    # Южные курорты
    'сочи': {'температура': (8, 12), 'погода': ['☀️ Солнечно', '⛅ Малооблачно', '🌧️ Дождь'], 'ветер': (1, 3)},
    'ялта': {'температура': (7, 11), 'погода': ['☀️ Ясно', '⛅ Облачно', '🌧️ Морось'], 'ветер': (2, 5)},
    'алушта': {'температура': (6, 10), 'погода': ['☀️ Солнечно', '⛅ Переменная облачность', '💨 Ветрено'],
               'ветер': (4, 7)},
    'геленджик': {'температура': (7, 11), 'погода': ['☀️ Ясно', '⛅ Малооблачно', '🌊 Штиль'], 'ветер': (1, 2)},
    'анапа': {'температура': (6, 10), 'погода': ['☀️ Солнечно', '⛅ Облачно', '💨 Легкий ветер'], 'ветер': (2, 4)},

    # За границей
    'киев': {'температура': (-3, 2), 'погода': ['☁️ Облачно', '🌧️ Мокрый снег', '🌫️ Туман'], ' ветер': (2, 5)},
    'минск': {'температура': (-4, 0), 'погода': ['❄️ Снег', '☁️ Пасмурно', '🌨️ Снегопад'], 'ветер': (3, 6)},
    'астана': {'температура': (-14, -9), 'погода': ['❄️ Снег', '💨 Сильный ветер', '🌨️ Пурга'], 'ветер': (6, 10)},
    'ташкент': {'температура': (3, 8), 'погода': ['☀️ Ясно', '⛅ Малооблачно', '🌫️ Пыль'], 'ветер': (1, 3)},
    'стамбул': {'температура': (9, 14), 'погода': ['🌧️ Дождь', '⛅ Облачно', '☀️ Солнечно'], 'ветер': (3, 7)},
    'париж': {'температура': (4, 8), 'погода': ['🌧️ Дождь', '☁️ Облачно', '🌫️ Туман'], 'ветер': (2, 4)},
    'лондон': {'температура': (5, 9), 'погода': ['🌧️ Морось', '☁️ Пасмурно', '🌫️ Тумано'], 'ветер': (3, 5)},
    'берлин': {'температура': (2, 6), 'погода': ['☁️ Облачно', '🌧️ Дождь', '⛅ Переменная облачность'], 'ветер': (2, 4)},
    'рим': {'температура': (10, 15), 'погода': ['☀️ Солнечно', '⛅ Малооблачно', '🌤️ Ясно'], 'ветер': (1, 3)},
    'нью-йорк': {'температура': (1, 5), 'погода': ['☁️ Облачно', '🌧️ Дождь', '💨 Ветрено'], 'ветер': (4, 8)},
}

# Сезонные модификаторы (для реалистичности)
SEASON_MODIFIERS = {
    12: (-5, -2),  # Декабрь
    1: (-7, -3),  # Январь
    2: (-6, -2),  # Февраль
    3: (-3, 2),  # Март
    4: (5, 10),  # Апрель
    5: (12, 18),  # Май
    6: (18, 23),  # Июнь
    7: (22, 27),  # Июль
    8: (20, 25),  # Август
    9: (15, 20),  # Сентябрь
    10: (8, 12),  # Октябрь
    11: (0, 4),  # Ноябрь
}


# ============ УТИЛИТЫ ДЛЯ ПРОВЕРКИ ПОДКЛЮЧЕНИЯ ============

def check_internet_connection():
    """Проверка подключения к интернету"""
    try:
        # Пробуем подключиться к DNS серверу Google
        socket.create_connection(("8.8.8.8", 53), timeout=5)
        print("✅ Интернет-соединение активно")
        return True
    except OSError as e:
        print(f"❌ Нет подключения к интернету: {e}")
        return False


# ============ ОБРАБОТЧИК ОШИБОК ============

async def error_handler(update: Update, context: CallbackContext):
    """Обработчик ошибок"""
    error = context.error

    if isinstance(error, TimedOut):
        print(f"⚠️ Таймаут соединения: {error}")
        try:
            # Пробуем отправить сообщение пользователю
            if update and update.effective_message:
                await update.effective_message.reply_text(
                    "⌛ Запрос занял слишком много времени.\n"
                    "Попробуйте еще раз или используйте другую команду."
                )
        except:
            pass

    elif isinstance(error, NetworkError):
        print(f"⚠️ Ошибка сети: {error}")
        try:
            if update and update.effective_message:
                await update.effective_message.reply_text(
                    "📡 Проблемы с сетью.\n"
                    "Проверьте подключение к интернету."
                )
        except:
            pass

    else:
        print(f"❌ Произошла ошибка: {error}")
        try:
            if update and update.effective_message:
                await update.effective_message.reply_text(
                    "😕 Произошла непредвиденная ошибка.\n"
                    "Мы уже работаем над её исправлением!"
                )
        except:
            pass


# ============ ФУНКЦИИ ДЛЯ TODO LIST ============

def load_todos():
    """Загрузка списков дел из файла"""
    if os.path.exists(TODO_FILE):
        try:
            with open(TODO_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}


def save_todos(todos):
    """Сохранение списков дел в файл"""
    with open(TODO_FILE, 'w', encoding='utf-8') as f:
        json.dump(todos, f, ensure_ascii=False, indent=2)


def get_user_todos(user_id):
    """Получение списка дел пользователя"""
    todos = load_todos()
    user_id_str = str(user_id)

    if user_id_str not in todos:
        todos[user_id_str] = []

    return todos, todos[user_id_str]


async def todo_command(update: Update, context: CallbackContext):
    """Команда для работы со списком дел"""
    try:
        user_id = update.effective_user.id
        todos, user_todos = get_user_todos(user_id)

        # Создаем клавиатуру
        keyboard = [
            ["📝 Добавить задачу", "📋 Мои задачи"],
            ["✅ Завершить задачу", "🗑️ Удалить задачу"],
            ["📅 Задачи на сегодня", "🗓️ Задачи на неделю"],
            ["📊 Статистика", "🧹 Очистить завершенные"],
            ["⬅️ Главное меню"]
        ]

        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

        # Подсчитываем задачи
        total_tasks = len(user_todos)
        completed_tasks = len([t for t in user_todos if t.get('completed', False)])
        today_tasks = len([t for t in user_todos if t.get('date') == datetime.now().strftime('%Y-%m-%d')])

        await update.message.reply_text(
            f"✅ *Список дел*\n\n"
            f"📊 *Статистика:*\n"
            f"• Всего задач: {total_tasks}\n"
            f"• Завершено: {completed_tasks}\n"
            f"• На сегодня: {today_tasks}\n\n"
            f"Выберите действие:",
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

        USER_STATES[user_id] = 'todo_menu'

    except Exception as e:
        print(f"❌ Ошибка в todo_command: {e}")
        await update.message.reply_text(
            "😕 Произошла ошибка при загрузке списка дел.\n"
            "Попробуйте еще раз."
        )


async def add_todo_task(update: Update, context: CallbackContext):
    """Добавление новой задачи"""
    try:
        user_id = update.effective_user.id

        if context.args:
            # Добавляем задачу из команды
            task_text = " ".join(context.args)
            await create_todo_task(update, user_id, task_text)
        else:
            # Запрашиваем ввод задачи
            USER_STATES[user_id] = 'adding_todo'
            await update.message.reply_text(
                "📝 *Добавление новой задачи:*\n\n"
                "Введите описание задачи:\n"
                "Пример: `Купить молоко`\n\n"
                "Для задачи с датой:\n"
                "`Задача /дата 2023-12-25`\n"
                "`Задача /сегодня`\n"
                "`Задача /завтра`",
                parse_mode='Markdown'
            )
    except Exception as e:
        print(f"❌ Ошибка в add_todo_task: {e}")
        await update.message.reply_text(
            "😕 Произошла ошибка при добавлении задачи.\n"
            "Попробуйте еще раз."
        )


async def create_todo_task(update: Update, user_id: int, task_text: str):
    """Создание задачи в списке дел"""
    try:
        todos, user_todos = get_user_todos(user_id)

        # Парсим дату, если указана
        task_date = None
        task_without_date = task_text

        if '/сегодня' in task_text:
            task_date = datetime.now().strftime('%Y-%m-%d')
            task_without_date = task_text.replace('/сегодня', '').strip()
        elif '/завтра' in task_text:
            task_date = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
            task_without_date = task_text.replace('/завтра', '').strip()
        elif '/дата' in task_text:
            parts = task_text.split('/дата')
            if len(parts) > 1:
                task_without_date = parts[0].strip()
                date_part = parts[1].strip()
                try:
                    # Пробуем разные форматы даты
                    for fmt in ('%Y-%m-%d', '%d.%m.%Y', '%d.%m'):
                        try:
                            task_date = datetime.strptime(date_part, fmt).strftime('%Y-%m-%d')
                            break
                        except:
                            continue
                except:
                    pass

        # Создаем задачу
        new_task = {
            'id': len(user_todos) + 1,
            'text': task_without_date if task_without_date else task_text,
            'created': datetime.now().strftime('%Y-%m-%d %H:%M'),
            'completed': False,
            'completed_date': None
        }

        if task_date:
            new_task['date'] = task_date

        user_todos.append(new_task)
        todos[str(user_id)] = user_todos
        save_todos(todos)

        # Формируем ответ
        response = f"✅ *Задача добавлена!*\n\n"
        response += f"📝 *Задача {new_task['id']}:*\n"
        response += f"{new_task['text']}\n"

        if 'date' in new_task:
            response += f"📅 *Срок:* {new_task['date']}\n"

        response += f"\n🔄 *Используйте:*\n"
        response += f"/todo - посмотреть все задачи\n"
        response += f"/done {new_task['id']} - отметить выполненной\n"
        response += f"/delete {new_task['id']} - удалить задачу"

        await update.message.reply_text(response, parse_mode='Markdown')

    except Exception as e:
        print(f"❌ Ошибка в create_todo_task: {e}")
        await update.message.reply_text(
            "😕 Произошла ошибка при создании задачи.\n"
            "Попробуйте еще раз."
        )


async def show_todos(update: Update, context: CallbackContext):
    """Показать все задачи пользователя"""
    try:
        user_id = update.effective_user.id
        todos, user_todos = get_user_todos(user_id)

        if not user_todos:
            await update.message.reply_text(
                "📭 *Ваш список дел пуст!*\n\n"
                "Добавьте первую задачу:\n"
                "/addtask <текст задачи>",
                parse_mode='Markdown'
            )
            return

        # Фильтруем задачи
        filter_type = context.args[0] if context.args else 'all'

        if filter_type == 'active':
            filtered_todos = [t for t in user_todos if not t.get('completed', False)]
            title = "📋 *Активные задачи:*"
        elif filter_type == 'completed':
            filtered_todos = [t for t in user_todos if t.get('completed', False)]
            title = "✅ *Завершенные задачи:*"
        elif filter_type == 'today':
            today = datetime.now().strftime('%Y-%m-%d')
            filtered_todos = [t for t in user_todos if t.get('date') == today]
            title = "📅 *Задачи на сегодня:*"
        else:
            filtered_todos = user_todos
            title = "📋 *Все задачи:*"

        if not filtered_todos:
            await update.message.reply_text(
                f"📭 Нет задач по фильтру '{filter_type}'",
                parse_mode='Markdown'
            )
            return

        # Формируем сообщение
        response = f"{title}\n\n"

        for task in filtered_todos:
            status = "✅" if task.get('completed', False) else "⏳"
            task_id = task['id']
            task_text = task['text']

            # Обрезаем длинный текст
            if len(task_text) > 50:
                task_text = task_text[:47] + "..."

            response += f"{status} *{task_id}.* {task_text}\n"

            if task.get('date'):
                response += f"   📅 {task['date']}\n"

            response += "\n"

        # Добавляем статистику
        total = len(user_todos)
        completed = len([t for t in user_todos if t.get('completed', False)])
        active = total - completed

        response += f"📊 *Статистика:* {completed}/{total} завершено ({active} активных)\n\n"
        response += "🔄 *Команды:*\n"
        response += "/done <номер> - завершить задачу\n"
        response += "/delete <номер> - удалить задачу\n"
        response += "/todo active - активные задачи\n"
        response += "/todo completed - завершенные задачи\n"
        response += "/todo today - задачи на сегодня"

        await update.message.reply_text(response, parse_mode='Markdown')

    except Exception as e:
        print(f"❌ Ошибка в show_todos: {e}")
        await update.message.reply_text(
            "😕 Произошла ошибка при загрузке задач.\n"
            "Попробуйте еще раз."
        )


async def complete_todo(update: Update, context: CallbackContext):
    """Отметить задачу как выполненную"""
    try:
        user_id = update.effective_user.id

        if context.args:
            try:
                task_id = int(context.args[0])
                todos, user_todos = get_user_todos(user_id)

                # Ищем задачу
                task_found = False
                for task in user_todos:
                    if task['id'] == task_id:
                        if not task.get('completed', False):
                            task['completed'] = True
                            task['completed_date'] = datetime.now().strftime('%Y-%m-%d %H:%M')
                            task_found = True
                            break

                if task_found:
                    todos[str(user_id)] = user_todos
                    save_todos(todos)

                    await update.message.reply_text(
                        f"🎉 *Задача {task_id} выполнена!*\n\n"
                        f"{task['text']}\n\n"
                        f"⏱️ Завершено: {task['completed_date']}",
                        parse_mode='Markdown'
                    )
                else:
                    await update.message.reply_text(
                        f"❌ Задача {task_id} не найдена или уже выполнена!\n"
                        f"Используйте /todo чтобы посмотреть список задач.",
                        parse_mode='Markdown'
                    )

            except ValueError:
                await update.message.reply_text(
                    "❌ Неверный номер задачи!\n"
                    "Использование: /done <номер задачи>\n"
                    "Пример: /done 1",
                    parse_mode='Markdown'
                )
        else:
            await update.message.reply_text(
                "❌ Укажите номер задачи!\n"
                "Использование: /done <номер задачи>\n"
                "Пример: /done 1",
                parse_mode='Markdown'
            )

    except Exception as e:
        print(f"❌ Ошибка в complete_todo: {e}")
        await update.message.reply_text(
            "😕 Произошла ошибка при завершении задачи.\n"
            "Попробуйте еще раз."
        )


async def delete_todo(update: Update, context: CallbackContext):
    """Удалить задачу"""
    try:
        user_id = update.effective_user.id

        if context.args:
            try:
                task_id = int(context.args[0])
                todos, user_todos = get_user_todos(user_id)

                # Ищем задачу
                task_found = None
                for i, task in enumerate(user_todos):
                    if task['id'] == task_id:
                        task_found = task
                        del user_todos[i]
                        break

                if task_found:
                    # Переиндексируем задачи
                    for idx, task in enumerate(user_todos, 1):
                        task['id'] = idx

                    todos[str(user_id)] = user_todos
                    save_todos(todos)

                    await update.message.reply_text(
                        f"🗑️ *Задача удалена:*\n\n"
                        f"{task_found['text']}",
                        parse_mode='Markdown'
                    )
                else:
                    await update.message.reply_text(
                        f"❌ Задача {task_id} не найдена!\n"
                        f"Используйте /todo чтобы посмотреть список задач.",
                        parse_mode='Markdown'
                    )

            except ValueError:
                await update.message.reply_text(
                    "❌ Неверный номер задачи!\n"
                    "Использование: /delete <номер задачи>\n"
                    "Пример: /delete 1",
                    parse_mode='Markdown'
                )
        else:
            await update.message.reply_text(
                "❌ Укажите номер задачи!\n"
                "Использование: /delete <номер задачи>\n"
                "Пример: /delete 1",
                parse_mode='Markdown'
            )

    except Exception as e:
        print(f"❌ Ошибка в delete_todo: {e}")
        await update.message.reply_text(
            "😕 Произошла ошибка при удалении задачи.\n"
            "Попробуйте еще раз."
        )


async def clear_completed_todos(update: Update, context: CallbackContext):
    """Очистить все завершенные задачи"""
    try:
        user_id = update.effective_user.id
        todos, user_todos = get_user_todos(user_id)

        # Сохраняем удаленные задачи для отчета
        completed_tasks = [t for t in user_todos if t.get('completed', False)]

        # Удаляем завершенные задачи
        user_todos = [t for t in user_todos if not t.get('completed', False)]

        # Переиндексируем
        for idx, task in enumerate(user_todos, 1):
            task['id'] = idx

        todos[str(user_id)] = user_todos
        save_todos(todos)

        await update.message.reply_text(
            f"🧹 *Очистка завершена!*\n\n"
            f"Удалено задач: {len(completed_tasks)}\n"
            f"Осталось задач: {len(user_todos)}\n\n"
            f"📋 Теперь ваш список содержит только активные задачи.",
            parse_mode='Markdown'
        )

    except Exception as e:
        print(f"❌ Ошибка в clear_completed_todos: {e}")
        await update.message.reply_text(
            "😕 Произошла ошибка при очистке задач.\n"
            "Попробуйте еще раз."
        )


async def todo_statistics(update: Update, context: CallbackContext):
    """Статистика по задачам"""
    try:
        user_id = update.effective_user.id
        todos, user_todos = get_user_todos(user_id)

        if not user_todos:
            await update.message.reply_text(
                "📊 *Статистика:*\n\n"
                "У вас пока нет задач!\n"
                "Добавьте первую: /addtask <задача>",
                parse_mode='Markdown'
            )
            return

        # Собираем статистику
        total = len(user_todos)
        completed = len([t for t in user_todos if t.get('completed', False)])
        active = total - completed

        # Задачи по датам
        tasks_by_date = {}
        for task in user_todos:
            if task.get('date'):
                date = task['date']
                if date not in tasks_by_date:
                    tasks_by_date[date] = {'total': 0, 'completed': 0}
                tasks_by_date[date]['total'] += 1
                if task.get('completed', False):
                    tasks_by_date[date]['completed'] += 1

        # Формируем отчет
        response = "📊 *Статистика ваших задач:*\n\n"

        # Общая статистика
        response += "📈 *Общая статистика:*\n"
        response += f"• Всего задач: {total}\n"
        response += f"• Завершено: {completed} ({completed / total * 100:.1f}%)\n"
        response += f"• Активных: {active}\n\n"

        # Продуктивность
        if len(user_todos) > 5:
            today = datetime.now()
            week_ago = today - timedelta(days=7)

            recent_tasks = [t for t in user_todos if 'created' in t]
            recent_tasks = [t for t in recent_tasks if datetime.strptime(t['created'], '%Y-%m-%d %H:%M') > week_ago]

            if recent_tasks:
                recent_completed = len([t for t in recent_tasks if t.get('completed', False)])
                response += f"📅 *За последнюю неделю:*\n"
                response += f"• Добавлено: {len(recent_tasks)}\n"
                response += f"• Завершено: {recent_completed}\n"
                response += f"• Продуктивность: {recent_completed / len(recent_tasks) * 100:.1f}%\n\n"

        # Советы
        if completed / total * 100 > 70:
            response += "🎉 *Отличная работа!* Вы очень продуктивны!\n"
        elif completed / total * 100 > 40:
            response += "👍 *Хорошие результаты!* Продолжайте в том же духе!\n"
        else:
            response += "💪 *Пора взяться за дела!* Начните с самых важных задач!\n"

        # Progress bar
        progress_bar_length = 10
        filled = int((completed / total) * progress_bar_length) if total > 0 else 0
        progress_bar = "█" * filled + "░" * (progress_bar_length - filled)

        response += f"\n📊 Прогресс: [{progress_bar}] {completed / total * 100:.1f}%"

        await update.message.reply_text(response, parse_mode='Markdown')

    except Exception as e:
        print(f"❌ Ошибка в todo_statistics: {e}")
        await update.message.reply_text(
            "😕 Произошла ошибка при загрузке статистики.\n"
            "Попробуйте еще раз."
        )


# ============ СУЩЕСТВУЮЩИЕ ФУНКЦИИ ============

async def start(update: Update, context: CallbackContext):
    """Обработчик команды /start с клавиатурой"""
    try:
        keyboard = [
            ["📰 Новости", "📰 Новости RSS"],
            ["💱 Курс валют", "🗺 Поиск мест"],
            ["🌤 Погода", "🚦 Дорожная ситуация"],
            ["✅ Список дел", "❓ Помощь"]
        ]

        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

        await update.message.reply_text(
            "👋 Привет! Я информационный бот.\n"
            "Теперь с *Списком дел* ✅\n\n"
            "Выберите интересующую вас информацию:",
            reply_markup=reply_markup,
            parse_mode='Markdown'
        )
    except Exception as e:
        print(f"❌ Ошибка в start: {e}")
        await update.message.reply_text(
            "😕 Произошла ошибка при запуске бота.\n"
            "Попробуйте еще раз или обратитесь к администратору."
        )


async def help_command(update: Update, context: CallbackContext):
    """Обработчик команды /help"""
    try:
        help_text = (
            "ℹ️ *Доступные команды и функции:*\n\n"
            "*/start* - Главное меню с клавиатурой\n"
            "*/news* - Актуальная информация из 2ГИС\n"
            "*/realnews* - Новости из российских СМИ\n"
            "*/currency* - Курсы валют ЦБ РФ\n"
            "*/weather <город>* - Погода в городе\n"
            "*/places <запрос>* - Поиск мест через 2ГИС\n"
            "*/traffic <город>* - Дорожная ситуация\n\n"
            "✅ *СПИСОК ДЕЛ:*\n"
            "*/todo* - Показать все задачи\n"
            "*/todo active* - Активные задачи\n"
            "*/todo completed* - Завершенные задачи\n"
            "*/todo today* - Задачи на сегодня\n"
            "*/addtask <задача>* - Добавить задачу\n"
            "*/done <номер>* - Завершить задачу\n"
            "*/delete <номер>* - Удалить задачу\n"
            "*/todostats* - Статистика по задачам\n"
            "*/clearcompleted* - Очистить завершенные\n\n"
            "*/help* - Эта справка\n\n"
            "Или используйте кнопки меню ↓"
        )
        await update.message.reply_text(help_text, parse_mode='Markdown')
    except Exception as e:
        print(f"❌ Ошибка в help_command: {e}")
        await update.message.reply_text(
            "😕 Произошла ошибка при загрузке справки.\n"
            "Попробуйте еще раз."
        )


async def news(update: Update, context: CallbackContext):
    """Актуальная информация через 2ГИС API"""
    try:
        api_key = TWOGIS_KEY
        city = " ".join(context.args) if context.args else "Москва"

        url = "https://catalog.api.2gis.ru/3.0/items"

        params = {
            'q': city,
            'fields': 'items.name,items.address,items.description,items.reviews,items.flags,items.point',
            'key': api_key,
            'page_size': 8,
            'sort': '-relevance'
        }

        response = requests.get(url, params=params, timeout=10)
        data = response.json()

        if data.get("meta", {}).get("code") == 200 and data.get("result", {}).get("items"):
            items = data["result"]["items"]

            news_text = f"📍 *Актуальная информация в {city}:*\n\n"

            for idx, item in enumerate(items[:6], 1):
                name = item.get('name', 'Без названия')
                address = item.get('address_name', 'Адрес не указан')
                description = item.get('description', '')
                flags = item.get('flags', [])
                reviews_count = item.get('reviews', {}).get('count', 0)

                emoji = "📍"
                if 'новое' in flags or 'new' in flags:
                    emoji = "🆕"
                elif 'популярное' in flags or 'popular' in flags:
                    emoji = "🔥"

                news_text += f"{idx}. {emoji} *{name}*\n"
                news_text += f"   📍 {address}\n"

                if description and len(description) > 5:
                    if len(description) > 80:
                        description = description[:77] + "..."
                    news_text += f"   📝 {description}\n"

                if reviews_count > 0:
                    news_text += f"   💬 Отзывов: {reviews_count}\n"

                lon = item.get('point', {}).get('lon')
                lat = item.get('point', {}).get('lat')
                if lon and lat:
                    news_text += f"   [🗺 Открыть в 2ГИС](https://2gis.ru/geo/{lon},{lat})\n"

                news_text += "\n"

            news_text += f"_Найдено мест: {len(items)}_"
            await update.message.reply_text(news_text, parse_mode='Markdown', disable_web_page_preview=True)

        else:
            await update.message.reply_text(
                f"ℹ️ Для города '{city}' пока нет информации.\n"
                f"Попробуйте команду /realnews для новостей."
            )

    except requests.exceptions.RequestException as e:
        await update.message.reply_text(f"⚠️ Ошибка подключения к 2ГИС: {str(e)}")
    except Exception as e:
        await update.message.reply_text(f"❌ Произошла ошибка: {str(e)}")


async def real_news(update: Update, context: CallbackContext):
    """Настоящие новости через RSS"""
    try:
        feeds = [
            ("https://lenta.ru/rss/news", "Lenta.ru"),
            ("https://ria.ru/export/rss2/index.xml", "РИА Новости"),
            ("https://www.interfax.ru/rss.asp", "Интерфакс"),
            ("https://tass.ru/rss/v2.xml", "ТАСС"),
        ]

        all_news = []

        for feed_url, source in feeds:
            try:
                feed = feedparser.parse(feed_url)
                for entry in feed.entries[:3]:
                    title = entry.title
                    link = entry.link

                    clean_title = title[:100] + "..." if len(title) > 100 else title

                    all_news.append({
                        'title': clean_title,
                        'source': source,
                        'link': link
                    })

                    if len(all_news) >= 10:
                        break

            except Exception as e:
                print(f"Ошибка парсинга {source}: {e}")
                continue

        if all_news:
            news_text = "📰 *Последние новости России:*\n\n"

            for idx, news_item in enumerate(all_news, 1):
                news_text += f"{idx}. *{news_item['title']}*\n"
                news_text += f"   📰 {news_item['source']}\n"
                news_text += f"   [Читать]({news_item['link']})\n\n"

            await update.message.reply_text(news_text, parse_mode='Markdown', disable_web_page_preview=True)
        else:
            await update.message.reply_text("❌ Не удалось загрузить новости.")

    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {str(e)}")


async def currency(update: Update, context: CallbackContext):
    """Получение курсов валют от ЦБ РФ"""
    try:
        url = "https://www.cbr.ru/scripts/XML_daily.asp"
        response = requests.get(url, timeout=10)
        response.raise_for_status()

        response.encoding = 'windows-1251'
        root = ET.fromstring(response.text)

        currencies = {}
        target_currencies = ['USD', 'EUR', 'CNY', 'GBP', 'JPY']

        for valute in root.findall('Valute'):
            char_code = valute.find('CharCode').text
            if char_code in target_currencies:
                name = valute.find('Name').text
                value = valute.find('Value').text.replace(',', '.')
                nominal = valute.find('Nominal').text

                value_float = float(value)
                value_per_one = value_float / float(nominal) if int(nominal) > 1 else value_float

                currencies[char_code] = {
                    'name': name,
                    'value': value_per_one,
                    'nominal': nominal
                }

        currency_text = "💱 *Курсы валют ЦБ РФ:*\n\n"

        symbols = {
            'USD': '🇺🇸',
            'EUR': '🇪🇺',
            'CNY': '🇨🇳',
            'GBP': '🇬🇧',
            'JPY': '🇯🇵'
        }

        for code in target_currencies:
            if code in currencies:
                curr = currencies[code]
                symbol = symbols.get(code, '')
                currency_text += f"{symbol} *{code}* ({curr['name']}):\n"
                currency_text += f"   {curr['value']:.2f} ₽ за {curr['nominal']} единиц\n\n"

        date_str = root.attrib.get('Date', '')
        if date_str:
            currency_text += f"_Курсы на {date_str}_"

        await update.message.reply_text(currency_text, parse_mode='Markdown')

    except requests.exceptions.RequestException as e:
        await update.message.reply_text(f"⚠️ Ошибка подключения к серверу ЦБ РФ: {str(e)}")
    except ET.ParseError as e:
        await update.message.reply_text("❌ Ошибка обработки данных от ЦБ РФ")
    except Exception as e:
        await update.message.reply_text(f"❌ Произошла ошибка: {str(e)}")


async def weather_command(update: Update, context: CallbackContext):
    """Обработчик команды /weather для получения погоды"""
    try:
        if context.args:
            city = " ".join(context.args)
            await get_simple_weather(update, city)
        else:
            USER_STATES[update.effective_user.id] = 'awaiting_weather_city'
            await update.message.reply_text(
                "🌤 *Введите название города:*\n\n"
                "*Примеры:*\n"
                "`Москва`, `Санкт-Петербург`, `Новосибирск`\n"
                "`Сочи`, `Ялта`, `Екатеринбург`\n"
                "`Париж`, `Лондон`, `Нью-Йорк`\n\n"
                "📊 *Доступно более 25 городов!*",
                parse_mode='Markdown'
            )
    except Exception as e:
        print(f"❌ Ошибка в weather_command: {e}")
        await update.message.reply_text(
            "😕 Произошла ошибка при получении погоды.\n"
            "Попробуйте еще раз."
        )


async def get_simple_weather(update: Update, city: str):
    """Простая демо-версия погоды с реалистичными данными"""
    try:
        city_lower = city.strip().lower()

        current_month = datetime.now().month
        season_temp_mod = SEASON_MODIFIERS.get(current_month, (0, 5))

        if city_lower in WEATHER_DATABASE:
            city_data = WEATHER_DATABASE[city_lower]

            base_temp_range = city_data['температура']
            temp = random.randint(
                base_temp_range[0] + season_temp_mod[0],
                base_temp_range[1] + season_temp_mod[1]
            )

            weather_type = random.choice(city_data['погода'])

            wind_range = city_data['ветер']
            wind_speed = random.randint(wind_range[0], wind_range[1])

            feels_like = temp - random.randint(0, 3) if wind_speed > 3 else temp

            if '❄️' in weather_type or '🌨️' in weather_type:
                humidity = random.randint(75, 95)
            elif '🌧️' in weather_type:
                humidity = random.randint(80, 100)
            elif '☀️' in weather_type:
                humidity = random.randint(30, 50)
            else:
                humidity = random.randint(50, 70)

            if '☀️' in weather_type:
                pressure = random.randint(755, 765)
            elif '🌧️' in weather_type or '❄️' in weather_type:
                pressure = random.randint(730, 745)
            else:
                pressure = random.randint(745, 755)

            sunrise = f"0{random.randint(7, 8)}:{random.randint(10, 59)}"
            sunset = f"{random.randint(16, 18)}:{random.randint(10, 59)}"

        else:
            temp = random.randint(-10, 15) + season_temp_mod[0]

            all_weather_types = []
            for data in WEATHER_DATABASE.values():
                all_weather_types.extend(data['погода'])
            weather_type = random.choice(list(set(all_weather_types)))

            wind_speed = random.randint(1, 7)
            feels_like = temp - random.randint(0, 3) if wind_speed > 3 else temp
            humidity = random.randint(40, 90)
            pressure = random.randint(730, 765)
            sunrise = f"0{random.randint(7, 8)}:{random.randint(10, 59)}"
            sunset = f"{random.randint(16, 18)}:{random.randint(10, 59)}"

        if temp >= 25:
            temp_emoji = "🔥"
        elif temp >= 20:
            temp_emoji = "☀️"
        elif temp >= 10:
            temp_emoji = "🌤️"
        elif temp >= 0:
            temp_emoji = "⛄"
        elif temp >= -10:
            temp_emoji = "❄️"
        else:
            temp_emoji = "🥶"

        if wind_speed <= 2:
            wind_emoji = "🍃"
        elif wind_speed <= 4:
            wind_emoji = "💨"
        elif wind_speed <= 7:
            wind_emoji = "🌬️"
        else:
            wind_emoji = "🌀"

        if temp >= 20:
            clothes = "👕 Футболка, шорты, сандали"
        elif temp >= 10:
            clothes = "👔 Рубашка, джинсы, кроссовки"
        elif temp >= 0:
            clothes = "🧥 Куртка, штаны, ботинки"
        elif temp >= -10:
            clothes = "🧣 Теплая куртка, шапка, перчатки"
        else:
            clothes = "🧤 Пуховик, термобелье, утепленные ботинки"

        city_display = city.title()
        weather_text = f"{weather_type.split()[0]} *Погода в {city_display}:*\n\n"

        weather_text += f"{temp_emoji} *Температура:* {temp}°C\n"
        weather_text += f"🤔 *Ощущается как:* {feels_like}°C\n"
        weather_text += f"📝 *Состояние:* {weather_type}\n"
        weather_text += f"{wind_emoji} *Ветер:* {wind_speed} м/с\n"
        weather_text += f"💧 *Влажность:* {humidity}%\n"
        weather_text += f"📊 *Давление:* {pressure} мм рт.ст.\n"
        weather_text += f"🌅 *Восход:* {sunrise}\n"
        weather_text += f"🌇 *Закат:* {sunset}\n\n"

        weather_text += "👔 *Что надеть:*\n"
        weather_text += f"   {clothes}\n\n"

        tomorrow_temp = temp + random.randint(-3, 3)
        tomorrow_weather = weather_type if random.random() > 0.3 else random.choice([
            '☀️ Солнечно', '☁️ Облачно', '🌧️ Дождь', '❄️ Снег'
        ])

        weather_text += "📅 *Завтра:*\n"
        weather_text += f"   {tomorrow_temp}°C, {tomorrow_weather}\n\n"

        current_time = datetime.now().strftime("%H:%M %d.%m.%Y")
        weather_text += f"🔄 *Обновлено:* {current_time}\n"
        weather_text += "ℹ️ *Это демо-версия.* Для реальных данных подключите API погоды."

        await update.message.reply_text(weather_text, parse_mode='Markdown')

    except Exception as e:
        print(f"❌ Ошибка в get_simple_weather: {e}")
        await update.message.reply_text(
            "😕 Произошла ошибка при получении погоды.\n"
            "Попробуйте другой город или используйте /help"
        )


async def places_command(update: Update, context: CallbackContext):
    """Обработчик команды /places для поиска мест"""
    try:
        if context.args:
            query = " ".join(context.args)
            await search_places(update, query)
        else:
            USER_STATES[update.effective_user.id] = 'awaiting_places_query'
            await update.message.reply_text(
                "🔍 *Введите запрос для поиска мест:*\n"
                "Например: `кафе Москва`, `аптека Санкт-Петербург`, `банкомат`",
                parse_mode='Markdown'
            )
    except Exception as e:
        print(f"❌ Ошибка в places_command: {e}")
        await update.message.reply_text(
            "😕 Произошла ошибка при поиске мест.\n"
            "Попробуйте еще раз."
        )


async def search_places(update: Update, query: str):
    """Поиск мест через 2ГИС API"""
    try:
        api_key = TWOGIS_KEY
        url = f"https://catalog.api.2gis.ru/3.0/items"

        params = {
            'q': query,
            'fields': 'items.point,items.address,items.name,items.reviews,items.flags',
            'key': api_key,
            'page_size': 5
        }

        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        if data.get("meta", {}).get("code") == 200 and data.get("result", {}).get("items"):
            items = data["result"]["items"]

            map_text = f"🗺 *Результаты поиска для «{query}»:*\n\n"

            for idx, item in enumerate(items, 1):
                name = item.get('name', 'Без названия')
                address = item.get('address_name', 'Адрес не указан')

                lon = item.get('point', {}).get('lon')
                lat = item.get('point', {}).get('lat')

                reviews_count = item.get('reviews', {}).get('count', 0)
                reviews_text = f"💬 {reviews_count}" if reviews_count > 0 else ""

                flags = item.get('flags', [])
                flags_text = ""
                if flags:
                    flags_text = f" 🏷 {', '.join(flags[:2])}"

                map_text += f"{idx}. *{name}*\n"
                map_text += f"   📍 {address}\n"
                if reviews_text:
                    map_text += f"   {reviews_text}\n"
                if flags_text:
                    map_text += f"   {flags_text}\n"

                if lon and lat:
                    map_text += f"   [🗺 Открыть в 2ГИС](https://2gis.ru/geo/{lon},{lat})\n"

                map_text += "\n"

            await update.message.reply_text(map_text, parse_mode='Markdown', disable_web_page_preview=True)
        else:
            await update.message.reply_text(f"🔍 По запросу «{query}» ничего не найдено.")

    except requests.exceptions.RequestException as e:
        await update.message.reply_text(f"⚠️ Ошибка подключения к 2ГИС: {str(e)}")
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка при поиске мест: {str(e)}")


async def traffic_command(update: Update, context: CallbackContext):
    """Обработчик команды /traffic для дорожной ситуации"""
    try:
        city = " ".join(context.args) if context.args else "Москва"
        await get_traffic_info(update, city)
    except Exception as e:
        print(f"❌ Ошибка в traffic_command: {e}")
        await update.message.reply_text(
            "😕 Произошла ошибка при получении информации о дорожной ситуации.\n"
            "Попробуйте еще раз."
        )


async def get_traffic_info(update: Update, city: str):
    """Получение информации о дорожной ситуации"""
    try:
        api_key = TWOGIS_KEY

        search_url = "https://catalog.api.2gis.ru/3.0/items"
        search_params = {
            'q': f'{city} дорожная ситуация',
            'fields': 'items.name,items.address,items.description',
            'key': api_key,
            'page_size': 5
        }

        response = requests.get(search_url, params=search_params, timeout=10)
        data = response.json()

        traffic_text = f"🚦 *Дорожная ситуация в {city}:*\n\n"

        if data.get("meta", {}).get("code") == 200 and data.get("result", {}).get("items"):
            items = data["result"]["items"]

            for idx, item in enumerate(items, 1):
                name = item.get('name', 'Объект')
                address = item.get('address_name', 'Адрес не указан')
                description = item.get('description', '')

                if any(word in name.lower() for word in ['камера', 'видеонаблюдение']):
                    emoji = '📹'
                elif any(word in name.lower() for word in ['дтп', 'авария', 'происшествие']):
                    emoji = '🚨'
                elif any(word in name.lower() for word in ['пробка', 'затор', 'загруженность']):
                    emoji = '🚗'
                elif any(word in name.lower() for word in ['ремонт', 'ограничение']):
                    emoji = '🚧'
                else:
                    emoji = '📍'

                traffic_text += f"{idx}. {emoji} *{name}*\n"
                traffic_text += f"   📍 {address}\n"
                if description:
                    traffic_text += f"   ℹ️ {description[:100]}...\n"
                traffic_text += "\n"
        else:
            traffic_text += "ℹ️ Нет информации о текущих дорожных событиях.\n"

        traffic_text += "\n_Для детальной информации используйте карты 2ГИС._"

        await update.message.reply_text(traffic_text, parse_mode='Markdown')

    except requests.exceptions.RequestException as e:
        await update.message.reply_text(f"⚠️ Ошибка подключения к 2ГИС: {str(e)}")
    except Exception as e:
        await update.message.reply_text(f"❌ Произошла ошибка: {str(e)}")


# ============ УЛУЧШЕННЫЙ ОБРАБОТЧИК КНОПОК ============

async def button_handler(update: Update, context: CallbackContext):
    """Обработчик нажатий на кнопки клавиатуры"""
    try:
        user_id = update.effective_user.id
        text = update.message.text

        # Проверяем состояния пользователя
        if user_id in USER_STATES:
            state = USER_STATES[user_id]

            if state == 'adding_todo':
                await create_todo_task(update, user_id, text)
                USER_STATES.pop(user_id, None)
                return

            elif state == 'awaiting_places_query':
                await search_places(update, text)
                USER_STATES.pop(user_id, None)
                return

            elif state == 'awaiting_traffic_city':
                await get_traffic_info(update, text)
                USER_STATES.pop(user_id, None)
                return

            elif state == 'awaiting_weather_city':
                await get_simple_weather(update, text)
                USER_STATES.pop(user_id, None)
                return

        # Обработка кнопок TODO меню
        if text == "📝 Добавить задачу":
            USER_STATES[user_id] = 'adding_todo'
            await update.message.reply_text(
                "📝 *Добавление новой задачи:*\n\n"
                "Введите описание задачи:",
                parse_mode='Markdown'
            )

        elif text == "📋 Мои задачи":
            await show_todos(update, context)

        elif text == "✅ Завершить задачу":
            await update.message.reply_text(
                "✅ *Завершить задачу:*\n\n"
                "Введите номер задачи:\n"
                "Пример: `1`\n\n"
                "Сначала посмотрите список: /todo",
                parse_mode='Markdown'
            )

        elif text == "🗑️ Удалить задачу":
            await update.message.reply_text(
                "🗑️ *Удалить задачу:*\n\n"
                "Введите номер задачи:\n"
                "Пример: `1`\n\n"
                "Сначала посмотрите список: /todo",
                parse_mode='Markdown'
            )

        elif text == "📅 Задачи на сегодня":
            await update.message.reply_text(
                "📅 *Задачи на сегодня:*\n\n"
                "Используйте:\n"
                "/todo today",
                parse_mode='Markdown'
            )

        elif text == "🗓️ Задачи на неделю":
            await update.message.reply_text(
                "🗓️ *Задачи на неделю:*\n\n"
                "Используйте:\n"
                "/addtask <задача> /сегодня - на сегодня\n"
                "/addtask <задача> /завтра - на завтра\n"
                "/addtask <задача> /дата 2023-12-25 - на конкретную дату",
                parse_mode='Markdown'
            )

        elif text == "📊 Статистика":
            await todo_statistics(update, context)

        elif text == "🧹 Очистить завершенные":
            await clear_completed_todos(update, context)

        elif text == "⬅️ Главное меню":
            await start(update, context)

        elif text == "✅ Список дел":
            await todo_command(update, context)

        # Обработка основного меню
        elif text == "📰 Новости":
            await news(update, context)
        elif text == "📰 Новости RSS":
            await real_news(update, context)
        elif text == "💱 Курс валют":
            await currency(update, context)
        elif text == "🌤 Погода":
            USER_STATES[user_id] = 'awaiting_weather_city'
            await update.message.reply_text(
                "🌤 *Введите название города:*\n\n"
                "*Популярные города:*\n"
                "`Москва` `СПб` `Новосибирск`\n"
                "`Екатеринбург` `Казань` `Сочи`\n"
                "`Ялта` `Париж` `Лондон`\n\n"
                "📊 *Поддерживается более 25 городов!*",
                parse_mode='Markdown'
            )
        elif text == "🗺 Поиск мест":
            USER_STATES[user_id] = 'awaiting_places_query'
            await update.message.reply_text(
                "🔍 *Введите запрос для поиска мест:*\n"
                "Например: `кафе Москва`, `аптека`, `банкомат`",
                parse_mode='Markdown'
            )
        elif text == "🚦 Дорожная ситуация":
            USER_STATES[user_id] = 'awaiting_traffic_city'
            await update.message.reply_text(
                "🚗 *Введите город для проверки дорожной ситуации:*\n"
                "Например: `Москва`, `Санкт-Петербург`, `Новосибирск`",
                parse_mode='Markdown'
            )
        elif text == "❓ Помощь":
            await help_command(update, context)
        else:
            # Если текст не распознан как команда, пробуем поиск мест
            await search_places(update, text)

    except Exception as e:
        print(f"❌ Ошибка в обработчике кнопок: {e}")
        # Пробуем отправить сообщение пользователю
        try:
            await update.message.reply_text(
                "😕 Произошла ошибка при обработке запроса.\n"
                "Попробуйте еще раз или используйте другую команду."
            )
        except:
            pass  # Если не удалось отправить сообщение об ошибке


async def unknown_command(update: Update, context: CallbackContext):
    """Обработчик неизвестных команд"""
    try:
        await update.message.reply_text(
            "❓ Неизвестная команда.\n"
            "Введите /help для получения списка команд или используйте кнопки меню."
        )
    except Exception as e:
        print(f"❌ Ошибка в unknown_command: {e}")


# ============ ЗАПУСК БОТА ============

def main():
    """Основная функция запуска бота"""
    try:
        # Проверяем интернет-соединение
        if not check_internet_connection():
            print("❌ Проверьте интернет-соединение перед запуском бота!")
            return

        if not TELEGRAM_TOKEN:
            print("❌ ОШИБКА: Не задан TELEGRAM_BOT_TOKEN!")
            print("Создайте файл .env со следующим содержанием:")
            print("TELEGRAM_BOT_TOKEN=ваш_токен_бота")
            print("TWOGIS_KEY=ваш_ключ_2gis")
            return

        if not TWOGIS_KEY or TWOGIS_KEY == "ваш_ключ_2gis_здесь":
            print("⚠️ ВНИМАНИЕ: Используется временный ключ 2ГИС.")
            print("Получите свой ключ на https://dev.2gis.ru")

        # Создаем Application с увеличенными таймаутами
        print("🔄 Создание приложения бота...")
        application = (
            Application.builder()
            .token(TELEGRAM_TOKEN)
            .read_timeout(30)  # Увеличиваем таймаут чтения
            .write_timeout(30)  # Увеличиваем таймаут записи
            .connect_timeout(30)  # Увеличиваем таймаут подключения
            .pool_timeout(30)  # Увеличиваем таймаут пула
            .build()
        )

        # Регистрируем обработчики команд
        print("📝 Регистрация обработчиков команд...")
        application.add_handler(CommandHandler("start", start))
        application.add_handler(CommandHandler("help", help_command))
        application.add_handler(CommandHandler("news", news))
        application.add_handler(CommandHandler("realnews", real_news))
        application.add_handler(CommandHandler("currency", currency))
        application.add_handler(CommandHandler("weather", weather_command))
        application.add_handler(CommandHandler("places", places_command))
        application.add_handler(CommandHandler("traffic", traffic_command))

        # Новые команды для списка дел
        application.add_handler(CommandHandler("todo", todo_command))
        application.add_handler(CommandHandler("addtask", add_todo_task))
        application.add_handler(CommandHandler("done", complete_todo))
        application.add_handler(CommandHandler("delete", delete_todo))
        application.add_handler(CommandHandler("todostats", todo_statistics))
        application.add_handler(CommandHandler("clearcompleted", clear_completed_todos))
        application.add_handler(CommandHandler("mytasks", show_todos))

        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, button_handler))
        application.add_handler(MessageHandler(filters.COMMAND, unknown_command))

        # Регистрируем обработчик ошибок
        application.add_error_handler(error_handler)

        print("\n" + "=" * 50)
        print("🤖 Бот успешно запущен!")
        print("=" * 50)
        print("✅ Добавлена функция 'Список дел' (To-Do List)")
        print("📁 Данные сохраняются в файл: todo_lists.json")
        print("🌤 Также доступны: Погода, Новости, Курсы валют, Поиск мест")
        print("🛡️ Добавлена обработка ошибок и увеличены таймауты")
        print("=" * 50)
        print("⚠️ ВНИМАНИЕ: Замените TWOGIS_KEY в файле .env!")
        print("=" * 50 + "\n")

        # Запускаем бота с обработкой ошибок
        application.run_polling(
            allowed_updates=Update.ALL_TYPES,
            drop_pending_updates=True,  # Игнорировать обновления, полученные во время простоя
            close_loop=False
        )

    except KeyboardInterrupt:
        print("\n🛑 Бот остановлен пользователем (Ctrl+C).")
    except Exception as e:
        print(f"\n❌ Критическая ошибка при запуске бота: {e}")
        print("Проверьте:")
        print("1. Интернет-соединение")
        print("2. Правильность TELEGRAM_TOKEN в файле .env")
        print("3. Доступность серверов Telegram")


if __name__ == "__main__":
    main()


    def main():
        """Основная функция запуска бота"""
        # ... ваш существующий код ...

        # Если на Render и не используется wsgi.py, запускаем polling
        if not os.getenv('RENDER') or __name__ == "__main__":
            application.run_polling(
                allowed_updates=Update.ALL_TYPES,
                drop_pending_updates=True,
                close_loop=False
            )


    if __name__ == "__main__":
        main()