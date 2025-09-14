from flask import Flask
from itsdangerous import URLSafeTimedSerializer
from datetime import timedelta
from flask_wtf.csrf import CSRFProtect

from config import SECRET_KEY

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}  # Разрешенные расширения файлов
UPLOAD_FOLDER = 'static/участник'
MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # Максимальный размер файла 10 МБ

def add_security(app):
    """Настройка защиты"""

    app.config['SECRET_KEY'] = SECRET_KEY  # Установите секретный ключ для сессий

    app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
    app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH
    app.config['SESSION_COOKIE_SECURE'] = True  # Только HTTPS
    app.config['SESSION_COOKIE_HTTPONLY'] = True  # Запрещаем доступ через JavaScript

    app.config['JSON_AS_ASCII'] = False
    app.config['SECRET_KEY'] = SECRET_KEY  # Установите секретный ключ для сессий
    app.serializer = URLSafeTimedSerializer(app.config['SECRET_KEY'])
    app.permanent_session_lifetime = timedelta(days=10)  # Установите время жизни сессии на 10 дней

    csrf = CSRFProtect(app)
    csrf.init_app(app) # защита csrf
    app.config['WTF_CSRF_ENABLED'] = True  # Включает CSRF-защиту для форм Flask-WTF
    app.config['PREFERRED_URL_SCHEME'] = 'https'  # Принудительное использование HTTPS
    app.config['PREFERRED_URL_SCHEME'] = 'https'  # Принудительное использование HTTPS
    app.config[
        'SESSION_COOKIE_SAMESITE'] = 'Lax'  # Предотвращает CSRF при переходе с другого сайта (можно 'Strict' или 'None')
    app.config['SESSION_REFRESH_EACH_REQUEST'] = False  # Не обновляет срок действия куки при каждом запросе

    @app.after_request
    def add_security_headers(response):
        """Защита заголовков"""
        response.headers['X-Frame-Options'] = 'DENY'  # Защита от Clickjacking
        response.headers['Content-Security-Policy'] = "frame-ancestors 'none';"  # Современная версия
        response.headers['X-Content-Type-Options'] = 'nosniff'  # Блокирует MIME-атаки
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'  # Безопасная передача заголовка Referer
        response.headers['Permissions-Policy'] = "geolocation=(), microphone=()"  # Отключает доступ к сенсорам
        return response

if __name__ == "__main__":
    app = Flask(__name__)
    create_app(app)