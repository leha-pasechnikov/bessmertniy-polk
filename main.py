import os
import subprocess
import logging

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("run_scripts.log"),
        logging.StreamHandler()
    ]
)

def run_scripts(scripts):
    logging.info('Запуск всех модулей...')

    processes = []
    for script in scripts:
        if not os.path.exists(script):
            logging.error(f"Файл {script} не найден! Пропускаем...")
            continue

        command = f"python {script}"
        logging.info(f"Запуск команды: {command}")

        try:
            process = subprocess.Popen(command, shell=True)
            processes.append(process)
        except Exception as e:
            logging.error(f"Ошибка при запуске скрипта {script}: {e}")

    for process in processes:
        try:
            process.wait()

        except Exception as e:
            logging.error(f"Ошибка при ожидании завершения процесса: {e}")

    logging.info('Все модули запущены')

if __name__ == "__main__":

    # Список скриптов для запуска
    scripts = [
        "сайт/app.py",  # сайт
        "телеграмм_бот/telegram_bot_db.py",  # телеграмм бот
        "резервное_копирование/backup.py",   # резервное копирование
        "логирование_доступа_в_интернет/internet_status.py" #логирование доступа в интернет
    ]

    run_scripts(scripts)