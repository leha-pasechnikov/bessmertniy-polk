from flask import Blueprint
import logging

# Создаем Blueprint для маршрутов
routes_bp = Blueprint('routes', __name__)
logger = logging.getLogger('app')

# Импортируем маршруты из других файлов
from .main import *
from .login import *
from .password import *
from .error import *
from .static_route import *
from .hero import *
from .participant import *
from .poisk import *
from .image_participant import *
from .reward import *
from .dynasti_man import *
from .table_graduates import *


# Функция для регистрации маршрутов в приложении
def init_routes(app):
    app.register_blueprint(routes_bp)