import os
import json
import logging
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

# Загружаем переменные из файла .env
load_dotenv()

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Загрузка токена из переменной окружения
TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
if not TOKEN:
    raise ValueError("Переменная окружения TELEGRAM_BOT_TOKEN не задана")

# ID администратора
ADMIN_ID = 6163803246

# Файл для постоянного хранения данных
DATA_FILE = "data.json"

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "advice": [],
        "ideas": [],
        "liked_advice": [],
        "liked_ideas": []
    }

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

data_store = load_data()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    logger.info(f"Пользователь {user.username} начал диалог")
    
    if user.id == ADMIN_ID:
        await update.message.reply_text(
            "Привет, админ!\n"
            "Команды:\n"
            "/advice - Посмотреть советы\n"
            "/ideas - Посмотреть идеи\n"
            "/liked_advice - Понравившиеся советы\n"
            "/liked_ideas - Понравившиеся идеи\n"
            "/like_advice <id> - Лайкнуть совет\n"
            "/like_idea <id> - Лайкнуть идею"
        )
    else:
        await update.message.reply_text(
            "Привет!\n"
            "Команды:\n"
            "/send_advice - Отправить совет\n"
            "/send_idea - Отправить идею для вайбкода"
        )

async def send_advice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.id != ADMIN_ID:
        await update.message.reply_text("Введите ваш совет:")
        context.user_data['waiting_for_advice'] = True
    else:
        await update.message.reply_text("Эта команда доступна только пользователям.")

async def send_idea(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.id != ADMIN_ID:
        await update.message.reply_text("Введите вашу идею для вайбкода:")
        context.user_data['waiting_for_idea'] = True
    else:
        await update.message.reply_text("Эта команда доступна только пользователям.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = update.message.text
    
    if context.user_data.get('waiting_for_advice'):
        advice_id = len(data_store["advice"]) + 1
        data_store["advice"].append({
            "id": advice_id,
            "user": user.username,
            "text": text
        })
        save_data(data_store)
        context.user_data['waiting_for_advice'] = False
        await update.message.reply_text(f"Совет #{advice_id} отправлен!")
        
        # Уведомление админа
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=f"Новый совет от {user.username}:\n{text}\nID: {advice_id}"
        )
        
    elif context.user_data.get('waiting_for_idea'):
        idea_id = len(data_store["ideas"]) + 1
        data_store["ideas"].append({
            "id": idea_id,
            "user": user.username,
            "text": text
        })
        save_data(data_store)
        context.user_data['waiting_for_idea'] = False
        await update.message.reply_text(f"Идея #{idea_id} отправлена!")
        
        # Уведомление админа
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=f"Новая идея от {user.username}:\n{text}\nID: {idea_id}"
        )

async def show_advice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    
    if not data_store["advice"]:
        await update.message.reply_text("Советов пока нет.")
        return
    
    advice_list = "\n".join([
        f"#{a['id']} от {a['user']}: {a['text']}" 
        for a in data_store["advice"]
    ])
    await update.message.reply_text(f"Список советов:\n{advice_list}")


async def show_ideas(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    
    if not data_store["ideas"]:
        await update.message.reply_text("Идей пока нет.")
        return
    
    ideas_list = "\n".join([
        f"#{i['id']} от {i['user']}: {i['text']}" 
        for i in data_store["ideas"]
    ])
    await update.message.reply_text(f"Список идей:\n{ideas_list}")

async def show_liked_advice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    
    if not data_store["liked_advice"]:
        await update.message.reply_text("Понравившихся советов нет.")
        return
    
    liked_list = "\n".join([
        f"#{a['id']} от {a['user']}: {a['text']}" 
        for a in data_store["liked_advice"]
    ])
    await update.message.reply_text(f"Понравившиеся советы:\n{liked_list}")

async def show_liked_ideas(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    
    if not data_store["liked_ideas"]:
        await update.message.reply_text("Понравившихся идей нет.")
        return
    
    liked_list = "\n".join([
        f"#{i['id']} от {i['user']}: {i['text']}" 
        for i in data_store["liked_ideas"]
    ])
    await update.message.reply_text(f"Понравившиеся идеи:\n{liked_list}")

async def like_advice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    
    if len(context.args) != 1:
        await update.message.reply_text("Использование: /like_advice <id>")
        return
    
    try:
        advice_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID должен быть числом.")
        return
    
    advice = next((a for a in data_store["advice"] if a["id"] == advice_id), None)
    if not advice:
        await update.message.reply_text("Совет не найден.")
        return
    
    if advice not in data_store["liked_advice"]:
        data_store["liked_advice"].append(advice)
        save_data(data_store)
        await update.message.reply_text(f"Совет #{advice_id} добавлен в понравившиеся.")
    else:
        await update.message.reply_text(f"Совет #{advice_id} уже в понравившихся.")

async def like_idea(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    
    if len(context.args) != 1:
        await update.message.reply_text("Использование: /like_idea <id>")
        return
    
    try:
        idea_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID должен быть числом.")
        return
    
    idea = next((i for i in data_store["ideas"] if i["id"] == idea_id), None)
    if not idea:
        await update.message.reply_text("Идея не найдена.")
        return
    
    if idea not in data_store["liked_ideas"]:
        data_store["liked_ideas"].append(idea)
        save_data(data_store)
        await update.message.reply_text(f"Идея #{idea_id} добавлена в понравившиеся.")
    else:
        await update.message.reply_text(f"Идея #{idea_id} уже в понравившихся.")

def main():
    app = Application.builder().token(TOKEN).build()
    
    # Регистрация хендлеров
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("send_advice", send_advice))
    app.add_handler(CommandHandler("send_idea", send_idea))
    app.add_handler(CommandHandler("advice", show_advice))
    app.add_handler(CommandHandler("ideas", show_ideas))
    app.add_handler(CommandHandler("liked_advice", show_liked_advice))
    app.add_handler(CommandHandler("liked_ideas", show_liked_ideas))
    app.add_handler(CommandHandler("like_advice", like_advice))
    app.add_handler(CommandHandler("like_idea", like_idea))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    # Запуск бота
    logger.info("Бот запущен")
    app.run_polling()

if __name__ == "__main__":
    main()