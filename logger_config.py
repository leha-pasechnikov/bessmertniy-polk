import logging
import os

project_root = os.path.dirname(os.path.abspath(__file__))
print(project_root)

def add_logging():
    """Функция для настройки логирования"""
    logging.basicConfig(
        level=logging.DEBUG,  # Уровень логирования (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',  # Формат записи
        handlers=[
            logging.FileHandler(os.path.join(project_root,"app.log")),  # Логи будут записываться в файл app.log
            logging.StreamHandler()  # Логи также будут выводиться в консоль
        ]
    )

    # Логгер для всего приложения
    logger = logging.getLogger(__name__)
    return logger
