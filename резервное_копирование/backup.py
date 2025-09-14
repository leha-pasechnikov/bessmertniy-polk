import subprocess
import datetime
import os
import shutil
import threading
import time
import logging
from config import MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE

# Настройка логирования
log_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backup.log")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8",
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)


def backup_mysql_db(user, password, host, database, backup_dir):
    try:
        date_str = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
        backup_file = f"{backup_dir}/{database}_{date_str}.sql"

        command = [
            "C:/Program Files/MySQL/MySQL Server 5.7/bin/mysqldump",
            f"--user={user}",
            f"--password={password}",
            f"--host={host}",
            database
        ]

        with open(backup_file, "w") as output_file:
            subprocess.run(command, stdout=output_file)

        logging.info(f"Резервное копирование завершено. Файл: {backup_file}")

    except Exception as err:
        logging.error(f'Ошибка при создании резервной копии: {str(err)}')


def compress_folder(source_folder, output_zip):
    try:
        shutil.make_archive(output_zip, 'zip', source_folder)
        logging.info(f'Резервная копия файлов завершена: {output_zip}.zip')
    except Exception as err:
        logging.error(f'Ошибка при создании резервной копии файлов: {str(err)}')


def save_data():
    while True:
        project_root = os.path.dirname(os.path.abspath(__file__))
        FOLDER_REZERV = os.path.join(project_root,
                                     f'резервная_копия_{datetime.datetime.now().strftime("%Y%m%d%H%M%S")}')
        parent_dir = os.path.dirname(project_root)
        FOLDER_SITE = os.path.join(parent_dir, 'сайт/static')

        os.makedirs(FOLDER_REZERV, exist_ok=True)

        logging.info("Сохранение данных...")

        # резервное копирование БД
        backup_mysql_db(MYSQL_USER, MYSQL_PASSWORD, MYSQL_HOST, MYSQL_DATABASE, FOLDER_REZERV)
        # резервное копирование файлов
        compress_folder(FOLDER_SITE,
                        os.path.join(FOLDER_REZERV, f'файлы_{datetime.datetime.now().strftime("%Y%m%d%H%M%S")}'))

        logging.info("Резервное копирование успешно завершено!")

        time.sleep(60 * 60 * 24)  # Ждать 1 день


save_data()
