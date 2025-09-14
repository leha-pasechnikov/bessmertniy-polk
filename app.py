from flask import Flask
import sys
import os

from routes import init_routes  # Импортируем функцию для инициализации маршрутов
from app_config import add_security
from logger_config import add_logging

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logger = add_logging()

"""Создание приложения"""
application = Flask(__name__)
add_security(application)
# Регистрация маршрутов
init_routes(application)

if __name__ == '__main__':
    application.run(host='0.0.0.0') # application.run(host='0.0.0.0', port=5002, debug=True)
