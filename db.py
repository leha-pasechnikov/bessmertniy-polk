import mysql.connector
import requests
import logging
import traceback
from config import MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE, MYSQL_LOGIN_URL

logger = logging.getLogger('app')

def get_hidden_fields(text):
    """Функция для поиска скрытых полей"""
    fields = {}
    for field in ['set_session', 'token', 'target']:
        start = text.find(f'name="{field}"')
        if start != -1:
            value_start = text.find('value="', start) + len('value="')
            value_end = text.find('"', value_start)
            value = text[value_start:value_end]
            fields[field] = value
    return fields


def login_to_phpmyadmin():
    """Вход в phpmyadmin"""
    try:
        session = requests.Session()

        # 1. Получаем страницу логина
        response = session.get(MYSQL_LOGIN_URL)
        if response.status_code != 200:
            logger.error("Не удалось получить страницу авторизации")
            return False

        # 2. Ищем скрытые поля
        hidden_fields = get_hidden_fields(response.text)

        # 3. Формируем данные для отправки
        form_data = {
            'pma_username': MYSQL_USER,
            'pma_password': MYSQL_PASSWORD,
            'server': 2,
            **hidden_fields
        }

        # 4. Отправляем POST-запрос на авторизацию
        login_response = session.post(MYSQL_LOGIN_URL, data=form_data)

        # 5. Проверяем вход
        if 'logout.php' in login_response.text:
            logger.info("Успешный вход в phpMyAdmin")
            return True
        else:
            logger.error("Ошибка авторизации в phpMyAdmin")
            return False
    except Exception as err:
        logger.error(f"Ошибка входа в phpMyAdmin: {traceback.format_exc()}")
        return False


def connect_to_db(attempt=1):
    """Подключение к БД с возможной попыткой 'разбудить' MYSQL"""
    try:
        conn = mysql.connector.connect(
            host=MYSQL_HOST,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE
        )
        logger.info("Успешное подключение к БД")
        return conn

    except Exception:
        logger.critical(f"Ошибка подключения к БД:\n{traceback.format_exc()}")

        if attempt >= 2:
            logger.error("Превышено количество попыток подключения к БД")
            return None

        logger.info("Пытаемся авторизоваться в phpMyAdmin и переподключиться...")
        if login_to_phpmyadmin():
            return connect_to_db(attempt + 1)
        else:
            logger.error("Не удалось войти в phpMyAdmin")

        return None

if __name__ == "__main__":
    connect_to_db()