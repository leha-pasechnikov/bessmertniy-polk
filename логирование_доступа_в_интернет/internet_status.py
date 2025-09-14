import time
import logging
import socket
import os

# Путь к файлу логов
log_file = os.path.join(os.path.dirname(__file__), "internet_status.log")

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(message)s",
    handlers=[
        logging.FileHandler(log_file, mode='a', encoding="utf-8"),
        logging.StreamHandler()
    ]
)

temp_status = None

def check_internet():
    global temp_status
    while True:
        try:
            socket.create_connection(("1.1.1.1", 53), 2)
            if temp_status is not True:
                logging.info("Интернет: Доступен (+)")
                temp_status = True
        except OSError:
            if temp_status is not False:
                logging.info("Интернет: Недоступен (-)")
                temp_status = False
        time.sleep(10)

if __name__ == "__main__":
    check_internet()
