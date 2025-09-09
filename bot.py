import logging
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    ConversationHandler, ContextTypes, filters
)
from form_handler import FormHandler
from config import BOT_TOKEN, FORM_URL

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Состояния разговора
(
    GET_NAME, GET_PHONE, GET_EMAIL,
    GET_MESSAGE, CONFIRMATION
) = range(5)


class TelegramBot:
    def __init__(self, token):
        self.application = Application.builder().token(token).build()
        self.form_handler = FormHandler(FORM_URL)
        self.user_data = {}

        # Регистрируем обработчики
        self.setup_handlers()

    def setup_handlers(self):
        conv_handler = ConversationHandler(
            entry_points=[CommandHandler('start', self.start)],
            states={
                GET_NAME: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, self.get_name)
                ],
                GET_PHONE: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, self.get_phone)
                ],
                GET_EMAIL: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, self.get_email)
                ],
                GET_MESSAGE: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, self.get_message)
                ],
                CONFIRMATION: [
                    MessageHandler(filters.Regex('^(Да|Нет)$'), self.confirmation)
                ],
            },
            fallbacks=[CommandHandler('cancel', self.cancel)],
        )

        self.application.add_handler(conv_handler)
        self.application.add_handler(CommandHandler("help", self.help_command))

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Начинает процесс заполнения формы"""
        user = update.message.from_user
        self.user_data[user.id] = {}

        await update.message.reply_text(
            "Привет! Я помогу тебе заполнить форму на сайте.\n"
            "Давай начнем. Как тебя зовут?",
            reply_markup=ReplyKeyboardRemove()
        )

        return GET_NAME

    async def get_name(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.message.from_user
        self.user_data[user.id]['name'] = update.message.text

        await update.message.reply_text(
            "Отлично! Теперь введите ваш номер телефона:"
        )

        return GET_PHONE

    async def get_phone(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.message.from_user
        self.user_data[user.id]['phone'] = update.message.text

        await update.message.reply_text(
            "Хорошо! Теперь введите ваш email:"
        )

        return GET_EMAIL

    async def get_email(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.message.from_user
        self.user_data[user.id]['email'] = update.message.text

        await update.message.reply_text(
            "Отлично! Теперь введите ваше сообщение или вопрос:"
        )

        return GET_MESSAGE

    async def get_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.message.from_user
        self.user_data[user.id]['message'] = update.message.text

        # Показываем подтверждение
        user_info = self.user_data[user.id]
        confirmation_text = (
            "Проверьте ваши данные:\n\n"
            f"Имя: {user_info.get('name', 'Не указано')}\n"
            f"Телефон: {user_info.get('phone', 'Не указан')}\n"
            f"Email: {user_info.get('email', 'Не указан')}\n"
            f"Сообщение: {user_info.get('message', 'Не указано')}\n\n"
            "Все верно? (Да/Нет)"
        )

        reply_keyboard = [['Да', 'Нет']]
        await update.message.reply_text(
            confirmation_text,
            reply_markup=ReplyKeyboardMarkup(
                reply_keyboard, one_time_keyboard=True,
                input_field_placeholder='Да или Нет?'
            )
        )

        return CONFIRMATION

    async def confirmation(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.message.from_user
        choice = update.message.text

        if choice == 'Да':
            # Отправляем форму
            form_data = {
                'name': self.user_data[user.id]['name'],
                'phone': self.user_data[user.id]['phone'],
                'email': self.user_data[user.id]['email'],
                'message': self.user_data[user.id]['message']
            }

            success, message = self.form_handler.submit_form(form_data)

            if success:
                await update.message.reply_text(
                    "✅ Форма успешно отправлена! Спасибо за обращение!",
                    reply_markup=ReplyKeyboardRemove()
                )
            else:
                await update.message.reply_text(
                    f"❌ Произошла ошибка при отправке формы: {message}",
                    reply_markup=ReplyKeyboardRemove()
                )
        else:
            await update.message.reply_text(
                "Хорошо, давайте начнем заново. Введите /start",
                reply_markup=ReplyKeyboardRemove()
            )

        # Очищаем данные пользователя
        if user.id in self.user_data:
            del self.user_data[user.id]

        return ConversationHandler.END

    async def cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.message.from_user
        if user.id in self.user_data:
            del self.user_data[user.id]

        await update.message.reply_text(
            "Операция отменена.",
            reply_markup=ReplyKeyboardRemove()
        )

        return ConversationHandler.END

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "Используйте /start для начала заполнения формы"
        )

    def run(self):
        """Запускает бота"""
        self.application.run_polling()


if __name__ == '__main__':
    bot = TelegramBot(BOT_TOKEN)
    bot.run()