import os
import shutil
import traceback
from PIL import Image
from transliterate import translit
from werkzeug.utils import secure_filename
import logging

from app_config import ALLOWED_EXTENSIONS
from config import PERCENTAGE_COMPRESSION_IMAGE

logger = logging.getLogger('app')

def allowed_file(filename):
    """Проверка файла на опасные символы"""
    # print('allowed_file', '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS)
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def is_safe_filename(filename):
    """Проверка файла на опасные символы"""
    # Используем secure_filename для получения безопасного имени файла
    filename = translit(filename, 'ru', reversed=True)  # Транслитерация с русского на латиницу
    secure_name = secure_filename(filename)
    # print('is_safe_filename=', filename, secure_name, ('..' in filename or '/' in filename or '\\' in filename))
    # Проверяем, что имя файла не содержит запрещенные символы и не включает пути
    return secure_name == filename and not ('..' in filename or '/' in filename or '\\' in filename)

def convert_image_to_webp(file, output_path):
    """Конвертация в WEBP"""
    img = Image.open(file)
    webp_path = os.path.splitext(output_path)[0] + ".webp"  # Меняем расширение на .webp
    img.save(webp_path, "WEBP", quality=PERCENTAGE_COMPRESSION_IMAGE)  # Сохраняем в WebP с качеством 80%
    return webp_path



def process_uploaded_file(file, id_participant, reward_folder_name, max_len=255, old_name=None):
    """Загрузка файлов на сервер"""
    # print('process_uploaded_file')
    try:
        if file.filename == '':
            return {'message': 'Название файла пустое', 'status':'error'}, 400

        print(allowed_file(file.filename), is_safe_filename(file.filename))
        if not allowed_file(file.filename) or not is_safe_filename(file.filename):
            return {'message': 'Некорректный тип или название файла (попробуйте убрать специальные символы)', 'status':'error'}, 400

        reward_folder = os.path.join(reward_folder_name, str(id_participant))
        os.makedirs(reward_folder, exist_ok=True)
        # print('sd', file.filename)
        rus_filename = translit(file.filename, 'ru', reversed=True)  # Транслитерация с русского на латиницу
        filename = secure_filename(rus_filename)
        # print('sdo', filename)
        file_path = os.path.join(reward_folder, filename)

        if old_name:
            try:
                old_name = 'static/' + old_name
                if old_name == file_path:
                    # Размер файла
                    file.seek(0, 2)  # Перемещаемся в конец файла
                    file_size = file.tell()  # Получаем текущую позицию (размер файла)
                    file.seek(0)  # Возвращаемся в начало файла для дальнейшего использования
                    if file_size == os.path.getsize(file_path):
                        new_url = file_path[7:] if len(file_path) > 7 else None
                        return {'new_url': new_url}, 200  # тот же файл по размеру и названию
            except Exception as err:
                logger.warn(str(err))
                # import traceback
                # print(traceback.format_exc())

        # Меняем расширение на .webp
        file_path = convert_image_to_webp(file, file_path)

        new_url = file_path[7:] if len(file_path) > 7 else None
        if len(new_url) > max_len:
            if os.path.exists(reward_folder):
                shutil.rmtree(reward_folder)

            return {'message': 'Слишком длинное название файла', 'status': 'error'}, 400

        return {'new_url': new_url}, 200
    except Exception as err:
        logger.error(str(err))
        return {'message': 'Ошибка на сервере', 'status': 'error'}, 500

