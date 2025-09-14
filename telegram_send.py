import threading
import requests
from config import ADMIN_ID_TELEGRAMM, TOKEN_TELEGRAMM
import logging

logger = logging.getLogger('app')

# Функция для отправки сообщения в Telegram админу
def send_telegram_notification(message):
    """Отправка уведомления в телеграмм"""
    try:
        url = f"https://api.telegram.org/bot{TOKEN_TELEGRAMM}/sendMessage"
        data = {
            'chat_id': ADMIN_ID_TELEGRAMM,
            'text': message,
        }
        requests.post(url, data=data)
    except Exception as err:
        logger.error(str(err))


# Обертка для асинхронного вызова send_telegram_notification
def send_notification_async(message):
    """Создание нового потока"""
    try:
        thread = threading.Thread(target=send_telegram_notification, args=(message,))
        thread.start()
    except Exception as err:
        logger.error(str(err))
