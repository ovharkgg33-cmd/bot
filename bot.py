import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Any
from enum import Enum

from telegram import (
    Update, 
    InlineKeyboardButton, 
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    filters,
    ContextTypes
)

# Настройка логгирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ============ КОНФИГУРАЦИЯ ============
TOKEN = "8310655726:AAEbM1utc2ps7uafW8VhXhoEfZKS5hhHLyU"
GROUP_CHAT_ID = "-5174031724"
ADMIN_IDS = [7199339023, 1134142164]

# ============ СОСТОЯНИЯ ДЛЯ ANKETЫ ============
NAME, GENDER, AGE, MINECRAFT_NICK, ACTIVITY, CONFIRM = range(6)

# ============ ХРАНИЛИЩА ДАННЫХ ============
applications = {}  # {application_id: application_data}
pending_applications = []  # Список ID ожидающих заявок
user_temp_data = {}  # Временные данные пользователей

# ============ КЛАВИАТУРЫ ============
gender_keyboard = ReplyKeyboardMarkup(
    [['Мужской', 'Женский'], ['Не указано']],
    resize_keyboard=True,
    one_time_keyboard=True
)

confirm_keyboard = ReplyKeyboardMarkup(
    [['✅ Отправить заявку', '🔄 Заполнить заново']],
    resize_keyboard=True,
    one_time_keyboard=True
)

# ============ ОБРАБОТЧИК КОМАНДЫ /START ============
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    
    # Проверяем наличие активной заявки
    for app_id, app_data in applications.items():
        if app_data['user_id'] == user.id and app_data['status'] == 'Ожидает':
            await update.message.reply_text(
                "⚠️ У вас уже есть заявка на рассмотрении.\n"
                "Дождитесь решения администрации.",
                reply_markup=ReplyKeyboardRemove()
            )
            return ConversationHandler.END

    # Начинаем анкету
    await update.message.reply_text(
        "🎮 <b>Добро пожаловать в систему подачи заявок на Minecraft сервер!</b>\n\n"
        "Для подачи заявки ответьте на несколько вопросов.\n\n"
        "<b>📝 Введите ваше имя:</b>",
        parse_mode='HTML',
        reply_markup=ReplyKeyboardRemove()
    )
    
    user_temp_data[user.id] = {
        'username': user.username,
        'full_name': user.full_name,
        'user_id': user.id
    }
    
    return NAME

# ============ ОБРАБОТЧИКИ ANKETЫ ============
async def process_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user_id = update.message.from_user.id
    user_temp_data[user_id]['name'] = update.message.text
    
    await update.message.reply_text(
        "<b>👤 Выберите ваш пол:</b>",
        parse_mode='HTML',
        reply_markup=gender_keyboard
    )
    
    return GENDER

async def process_gender(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user_id = update.message.from_user.id
    user_temp_data[user_id]['gender'] = update.message.text
    
    await update.message.reply_text(
        "<b>🎂 Введите ваш возраст:</b>",
        parse_mode='HTML',
        reply_markup=ReplyKeyboardRemove()
    )
    
    return AGE

async def process_age(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user_id = update.message.from_user.id
    user_temp_data[user_id]['age'] = update.message.text
    
    await update.message.reply_text(
        "<b>🕹️ Введите ваш ник в Minecraft:</b>",
        parse_mode='HTML'
    )
    
    return MINECRAFT_NICK

async def process_minecraft_nick(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user_id = update.message.from_user.id
    user_temp_data[user_id]['minecraft_nick'] = update.message.text
    
    await update.message.reply_text(
        "<b>🌟 Расскажите, чем вы планируете заниматься на сервере "
        "или ваша мотивация для игры:</b>\n\n"
        "<i>(Примеры: строительство, редстоун, исследования, RP и т.д.)</i>",
        parse_mode='HTML'
    )
    
    return ACTIVITY

async def process_activity(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user_id = update.message.from_user.id
    user_temp_data[user_id]['activity'] = update.message.text
    
    # Формируем предпросмотр заявки
    data = user_temp_data[user_id]
    
    preview_text = (
        "<b>📋 Предпросмотр вашей заявки:</b>\n\n"
        f"👤 <b>Имя:</b> {data.get('name', 'Не указано')}\n"
        f"⚧ <b>Пол:</b> {data.get('gender', 'Не указано')}\n"
        f"🎂 <b>Возраст:</b> {data.get('age', 'Не указано')}\n"
        f"🕹️ <b>Ник в Minecraft:</b> <code>{data.get('minecraft_nick', 'Не указано')}</code>\n"
        f"🌟 <b>Деятельность/Мотивация:</b>\n{data.get('activity', 'Не указано')}\n\n"
        "✅ <b>Если все верно, нажмите 'Отправить заявку'</b>\n"
        "🔄 <b>Если нужно исправить - 'Заполнить заново'</b>"
    )
    
    await update.message.reply_text(
        preview_text,
        parse_mode='HTML',
        reply_markup=confirm_keyboard
    )
    
    return CONFIRM

async def process_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.message.from_user
    user_id = user.id
    choice = update.message.text
    
    if choice == '🔄 Заполнить заново':
        await update.message.reply_text(
            "<b>🔄 Начинаем заполнение заново.</b>\n\n"
            "<b>📝 Введите ваше имя:</b>",
            parse_mode='HTML',
            reply_markup=ReplyKeyboardRemove()
        )
        user_temp_data[user_id] = {
            'username': user.username,
            'full_name': user.full_name,
            'user_id': user.id
        }
        return NAME
    
    # Создаем заявку
    data = user_temp_data[user_id]
    application_id = f"{user_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    application_data = {
        'id': application_id,
        'user_id': user_id,
        'username': user.username,
        'full_name': user.full_name,
        'name': data.get('name'),
        'gender': data.get('gender'),
        'age': data.get('age'),
        'minecraft_nick': data.get('minecraft_nick'),
        'activity': data.get('activity'),
        'status': 'Ожидает',
        'date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'moderator': None
    }
    
    # Сохраняем заявку
    applications[application_id] = application_data
    pending_applications.append(application_id)
    
    # Создаем сообщение для группы
    application_text = (
        "<b>📨 НОВАЯ ЗАЯВКА НА СЕРВЕР</b>\n\n"
        f"👤 <b>Имя:</b> {data.get('name', 'Не указано')}\n"
        f"👥 <b>Telegram:</b> @{user.username if user.username else 'скрыт'}\n"
        f"⚧ <b>Пол:</b> {data.get('gender', 'Не указано')}\n"
        f"🎂 <b>Возраст:</b> {data.get('age', 'Не указано')}\n"
        f"🕹️ <b>Ник в Minecraft:</b> <code>{data.get('minecraft_nick', 'Не указано')}</code>\n"
        f"🌟 <b>Деятельность/Мотивация:</b>\n{data.get('activity', 'Не указано')}\n\n"
        f"🆔 <b>ID заявки:</b> <code>{application_id}</code>\n"
        f"📅 <b>Дата:</b> {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    
    # Кнопки для модерации
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Принять", 
                callback_data=f"approve_{application_id}"),
            InlineKeyboardButton("❌ Отклонить", 
                callback_data=f"reject_{application_id}")
        ]
    ])
    
    # Отправляем в группу
    try:
        await context.bot.send_message(
            chat_id=GROUP_CHAT_ID,
            text=application_text,
            parse_mode='HTML',
            reply_markup=keyboard
        )
    except Exception as e:
        logger.error(f"Не удалось отправить в группу: {e}")
        await update.message.reply_text(
            "❌ Ошибка отправки заявки. Попробуйте позже.",
            reply_markup=ReplyKeyboardRemove()
        )
        return ConversationHandler.END
    
    # Отправляем подтверждение пользователю
    await update.message.reply_text(
        "✅ <b>Ваша заявка успешно отправлена на рассмотрение!</b>\n\n"
        "Ожидайте решения администрации. Обычно это занимает до 24 часов.\n\n"
        "Для подачи новой заявки используйте /start",
        parse_mode='HTML',
        reply_markup=ReplyKeyboardRemove()
    )
    
    # Очищаем временные данные
    if user_id in user_temp_data:
        del user_temp_data[user_id]
    
    return ConversationHandler.END

# ============ ОБРАБОТКА КНОПОК МОДЕРАЦИИ ============
async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    # Определяем тип действия и ID заявки
    if '_' not in query.data:
        return
    
    action, application_id = query.data.split('_', 1)
    
    if application_id not in applications:
        await query.edit_message_text(
            text="❌ Заявка не найдена или уже обработана.",
            parse_mode='HTML'
        )
        return
    
    application = applications[application_id]
    moderator = query.from_user.username or query.from_user.full_name
    
    if action == 'approve':
        # Обновляем статус заявки
        application['status'] = 'Принята'
        application['moderator'] = moderator
        
        # Удаляем из списка ожидающих
        if application_id in pending_applications:
            pending_applications.remove(application_id)
        
        # Обновляем текст заявки в группе
        original_text = query.message.text_html if hasattr(query.message, 'text_html') else query.message.text
        new_text = original_text + f"\n\n✅ <b>ЗАЯВКА ПРИНЯТА</b>\n👨‍⚖️ Модератор: @{moderator}"
        await query.edit_message_text(
            text=new_text,
            parse_mode='HTML'
        )
        
        # Отправляем сообщение пользователю с новым текстом
        try:
            await context.bot.send_message(
                chat_id=application['user_id'],
                text=f"🎉 <b>Ваша заявка принята!</b>\n\n"
                     f"Добро пожаловать на сервер!\n\n"
                     f"📌 <b>Администрация скоро добавит в группу</b>\n\n"
                     f"Ожидайте дальнейших инструкций!",
                parse_mode='HTML'
            )
        except Exception as e:
            logger.error(f"Не удалось отправить сообщение пользователю: {e}")
        
    elif action == 'reject':
        # Обновляем статус заявки
        application['status'] = 'Отклонена'
        application['moderator'] = moderator
        
        # Удаляем из списка ожидающих
        if application_id in pending_applications:
            pending_applications.remove(application_id)
        
        # Обновляем текст заявки в группе
        original_text = query.message.text_html if hasattr(query.message, 'text_html') else query.message.text
        new_text = original_text + f"\n\n❌ <b>ЗАЯВКА ОТКЛОНЕНА</b>\n👨‍⚖️ Модератор: @{moderator}"
        await query.edit_message_text(
            text=new_text,
            parse_mode='HTML'
        )
        
        # Отправляем сообщение пользователю
        try:
            await context.bot.send_message(
                chat_id=application['user_id'],
                text="😔 <b>Ваша заявка отклонена.</b>\n\n"
                     "<b>Возможные причины:</b>\n"
                     "• Неполная информация\n"
                     "• Нарушение правил сервера\n"
                     "• Технические причины\n\n"
                     "Вы можете подать новую заявку через /start",
                parse_mode='HTML'
            )
        except Exception as e:
            logger.error(f"Не удалось отправить сообщение пользователю: {e}")

# ============ КОМАНДЫ ДЛЯ АДМИНИСТРАТОРОВ ============
async def list_applications(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    
    if user_id not in ADMIN_IDS:
        await update.message.reply_text("⛔ У вас нет прав для этой команды.")
        return
    
    if not applications:
        await update.message.reply_text("📭 Список заявок пуст.")
        return
    
    page = 0
    if context.args:
        try:
            page = int(context.args[0]) - 1
        except ValueError:
            pass
    
    sorted_apps = sorted(
        applications.values(),
        key=lambda x: x['date'],
        reverse=True
    )
    
    apps_per_page = 5
    total_pages = (len(sorted_apps) + apps_per_page - 1) // apps_per_page
    page = max(0, min(page, total_pages - 1))
    
    start_idx = page * apps_per_page
    end_idx = start_idx + apps_per_page
    
    message = f"<b>📋 Список заявок</b> (Страница {page + 1}/{total_pages})\n\n"
    
    for i, app in enumerate(sorted_apps[start_idx:end_idx], start=1):
        status_icon = {
            'Ожидает': '⏳',
            'Принята': '✅',
            'Отклонена': '❌'
        }.get(app['status'], '❓')
        
        message += (
            f"{status_icon} <b>Заявка {start_idx + i}</b>\n"
            f"👤 Имя: {app.get('name', 'Не указано')}\n"
            f"🆔 Ник: @{app.get('username', 'скрыт')}\n"
            f"🎮 Minecraft: <code>{app.get('minecraft_nick', 'Не указано')}</code>\n"
            f"📅 Дата: {app.get('date', 'Не указано')}\n"
            f"📊 Статус: {app['status']}\n"
            f"🆔 ID: <code>{app['id']}</code>\n"
        )
        
        if app['moderator']:
            message += f"👨‍⚖️ Модератор: @{app['moderator']}\n"
        
        message += "─" * 30 + "\n"
    
    # Статистика
    total = len(applications)
    pending = sum(1 for app in applications.values() if app['status'] == 'Ожидает')
    approved = sum(1 for app in applications.values() if app['status'] == 'Принята')
    rejected = sum(1 for app in applications.values() if app['status'] == 'Отклонена')
    
    message += f"\n<b>📊 Статистика:</b>\n"
    message += f"📈 Всего заявок: {total}\n"
    message += f"⏳ Ожидают: {pending}\n"
    message += f"✅ Принято: {approved}\n"
    message += f"❌ Отклонено: {rejected}\n"
    
    if total_pages > 1:
        message += f"\n📄 Используйте: <code>/list {page + 2}</code> для следующей страницы"
    
    await update.message.reply_text(message, parse_mode='HTML')

async def view_application(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    
    if user_id not in ADMIN_IDS:
        await update.message.reply_text("⛔ У вас нет прав для этой команды.")
        return
    
    if not context.args:
        await update.message.reply_text(
            "ℹ️ Использование: <code>/view &lt;ID_заявки&gt;</code>\n"
            "Пример: <code>/view 123456789_20231231120000</code>",
            parse_mode='HTML'
        )
        return
    
    app_id = context.args[0]
    
    if app_id not in applications:
        await update.message.reply_text("❌ Заявка не найдена.")
        return
    
    app = applications[app_id]
    
    message = (
        "<b>📄 Детали заявки</b>\n\n"
        f"🆔 <b>ID:</b> <code>{app['id']}</code>\n"
        f"📅 <b>Дата:</b> {app.get('date', 'Не указано')}\n"
        f"📊 <b>Статус:</b> {app['status']}\n\n"
        
        f"<b>👤 Данные пользователя:</b>\n"
        f"• Имя: {app.get('name', 'Не указано')}\n"
        f"• Telegram: @{app.get('username', 'скрыт')}\n"
        f"• ID пользователя: <code>{app.get('user_id', 'Не указано')}</code>\n\n"
        
        f"<b>📋 Информация:</b>\n"
        f"• Пол: {app.get('gender', 'Не указано')}\n"
        f"• Возраст: {app.get('age', 'Не указано')}\n"
        f"• Ник в Minecraft: <code>{app.get('minecraft_nick', 'Не указано')}</code>\n\n"
        
        f"<b>🌟 Деятельность/Мотивация:</b>\n{app.get('activity', 'Не указано')}\n"
    )
    
    if app['moderator']:
        message += f"\n<b>👨‍⚖️ Модератор:</b> @{app['moderator']}"
    
    await update.message.reply_text(message, parse_mode='HTML')

async def pending(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    
    if user_id not in ADMIN_IDS:
        await update.message.reply_text("⛔ У вас нет прав для этой команды.")
        return
    
    if not pending_applications:
        await update.message.reply_text("✅ Нет заявок, ожидающих рассмотрения.")
        return
    
    message = "<b>⏳ Заявки, ожидающие рассмотрения:</b>\n\n"
    
    for i, app_id in enumerate(pending_applications[:10], 1):
        app = applications.get(app_id, {})
        message += (
            f"{i}. <b>{app.get('name', 'Неизвестно')}</b>\n"
            f"   Ник: <code>{app.get('minecraft_nick', 'Не указано')}</code>\n"
            f"   Возраст: {app.get('age', 'Не указано')}\n"
            f"   ID: <code>{app_id}</code>\n"
            f"   ──────────────\n"
        )
    
    if len(pending_applications) > 10:
        message += f"\n... и еще {len(pending_applications) - 10} заявок"
    
    await update.message.reply_text(message, parse_mode='HTML')

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    
    if user_id not in ADMIN_IDS:
        await update.message.reply_text("⛔ У вас нет прав для этой команды.")
        return
    
    total = len(applications)
    pending_count = len(pending_applications)
    approved = sum(1 for app in applications.values() if app['status'] == 'Принята')
    rejected = sum(1 for app in applications.values() if app['status'] == 'Отклонена')
    
    stats_text = (
        "<b>📊 Статистика заявок:</b>\n\n"
        f"📈 Всего заявок: {total}\n"
        f"⏳ Ожидают рассмотрения: {pending_count}\n"
        f"✅ Принято: {approved}\n"
        f"❌ Отклонено: {rejected}\n\n"
        
        f"<b>📅 За последнее время:</b>\n"
        f"Заявок за последний час: {sum(1 for app in applications.values() if is_recent(app.get('date'), hours=1))}\n"
        f"Заявок за сегодня: {sum(1 for app in applications.values() if is_recent(app.get('date'), hours=24))}\n\n"
        
        f"<b>📋 Доступные команды:</b>\n"
        f"<code>/list</code> - список всех заявок\n"
        f"<code>/pending</code> - ожидающие заявки\n"
        f"<code>/view &lt;id&gt;</code> - детали заявки"
    )
    
    await update.message.reply_text(stats_text, parse_mode='HTML')

def is_recent(date_str, hours=24):
    if not date_str:
        return False
    try:
        date_obj = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
        return datetime.now() - date_obj < timedelta(hours=hours)
    except:
        return False

# ============ ВСПОМОГАТЕЛЬНЫЕ КОМАНДЫ ============
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.message.from_user
    logger.info(f"Пользователь {user.id} отменил заполнение заявки.")
    
    if user.id in user_temp_data:
        del user_temp_data[user.id]
    
    await update.message.reply_text(
        '❌ Заполнение заявки отменено.\n\n'
        'Для начала новой заявки используйте /start',
        reply_markup=ReplyKeyboardRemove()
    )
    
    return ConversationHandler.END

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "<b>🤖 Меню помощи</b>\n\n"
        
        "<b>👤 Для игроков:</b>\n"
        "<code>/start</code> - подать заявку на сервер\n"
        "<code>/help</code> - показать это меню\n\n"
        
        "<b>👨‍⚖️ Для администраторов:</b>\n"
        "<code>/list [страница]</code> - список всех заявок\n"
        "<code>/pending</code> - заявки на рассмотрении\n"
        "<code>/view &lt;id&gt;</code> - детали заявки\n"
        "<code>/stats</code> - статистика заявок\n\n"
        
        "<b>📝 Процесс подачи заявки:</b>\n"
        "1. Введите /start\n"
        "2. Ответьте на вопросы\n"
        "3. Подтвердите отправку\n"
        "4. Ждите решения администрации\n\n"
        
        "<b>⏰ Время рассмотрения:</b> до 24 часов"
    )
    
    await update.message.reply_text(help_text, parse_mode='HTML')

async def unknown(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "❌ Неизвестная команда. Используйте /help для списка команд."
    )

# ============ ОСНОВНАЯ ФУНКЦИЯ ============
async def main() -> None:
    # Создаем Application
    application = Application.builder().token(TOKEN).build()
    
    # ConversationHandler для анкеты
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_name)
            ],
            GENDER: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_gender)
            ],
            AGE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_age)
            ],
            MINECRAFT_NICK: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_minecraft_nick)
            ],
            ACTIVITY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_activity)
            ],
            CONFIRM: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_confirm)
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
    
    # Регистрируем все обработчики
    application.add_handler(conv_handler)
    application.add_handler(CallbackQueryHandler(button_callback, pattern="^(approve|reject)_"))
    application.add_handler(CommandHandler("list", list_applications))
    application.add_handler(CommandHandler("view", view_application))
    application.add_handler(CommandHandler("pending", pending))
    application.add_handler(CommandHandler("stats", stats))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(MessageHandler(filters.COMMAND, unknown))
    
    # Запуск бота
    print("=" * 50)
    print("🤖 Бот для заявок в Minecraft запускается...")
    print(f"👥 Администраторы: {ADMIN_IDS}")
    print(f"📢 Группа для заявок: {GROUP_CHAT_ID}")
    print("=" * 50)
    
    await application.initialize()
    await application.start()
    await application.updater.start_polling()
    
    print("✅ Бот успешно запущен и работает!")
    
    # Бот работает до принудительной остановки
    await asyncio.Event().wait()

if __name__ == '__main__':
    # Для корректной работы на Windows
    import platform
    if platform.system() == 'Windows':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⚠️ Бот остановлен пользователем.")
