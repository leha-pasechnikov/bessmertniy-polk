from . import routes_bp, logger
from flask import request, jsonify
from werkzeug.exceptions import RequestEntityTooLarge
from mysql.connector import IntegrityError
import os
import shutil

from db import connect_to_db
from upload_file import process_uploaded_file
from telegram_send import send_notification_async
from auth import get_session
from app_config import UPLOAD_FOLDER

@routes_bp.route('/image_participant/<int:id_participant>/<int:id_image_participant>',
           methods=['GET', 'POST', 'DELETE', 'PUT'])
def image_participant(id_participant, id_image_participant):
    '''
    Работа с страницей дополнительных изображений
    id_image_participant = 0 при:
        - request.method = POST заполнение auto_increment
        - request.method = GET поиск по id_participant, а не id_image_participant
    '''
    if id_image_participant < 0 or (id_image_participant == 0 and request.method not in ['POST', 'GET']):
        return jsonify({'status': 'error', 'message': 'Некорректный id'}), 400

    # Обработка GET без проверки session
    if request.method == 'GET':
        try:
            conn = connect_to_db()
            cursor = conn.cursor(dictionary=True)

            # можно добавить фильтр на видимость по участнику
            if id_image_participant == 0:
                cursor.execute("SELECT * FROM image_participant WHERE participant_id = %s", (id_participant,))
                image_participant = cursor.fetchall()
            else:
                cursor.execute("SELECT * FROM image_participant WHERE id = %s", (id_image_participant,))
                image_participant = cursor.fetchone()

            if not image_participant:
                return jsonify({'status': 'error', 'message': 'Фотография не найдена'}), 404

            return jsonify({"status": "success", "message": image_participant}), 200

        except Exception as e:
            logger.error(str(e))
            return jsonify({'status': 'error', 'message': f'Ошибка на сервере'}), 500
        finally:
            if 'cursor' in locals() and cursor:
                cursor.close()
            if 'conn' in locals() and conn:
                conn.close()

    session = get_session()

    if 'id' not in session:
        return jsonify({'status': 'error', 'message': 'Сначала войдите'}), 401

    try:
        conn = connect_to_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM image_participant WHERE id = %s AND participant_id = %s",
                       (id_image_participant, id_participant))
        image_participant = cursor.fetchone()

        logger.debug(image_participant)

        if not image_participant and request.method != 'POST':
            return jsonify({'status': 'error', 'message': 'Фотография не найдена'}), 404

        cursor.execute("SELECT * FROM participant WHERE id = %s", (id_participant,))
        participant = cursor.fetchone()

        if image_participant and request.method == 'POST':
            return jsonify({'status': 'error', 'message': 'Такая фотография уже есть'}), 404

        if participant is None or participant['id_user_create'] != session['id']:
            return jsonify({'status': 'error', 'message': 'Попытка изменить чужие данные'}), 403

        reward_folder1 = os.path.join(UPLOAD_FOLDER, str(id_participant))
        reward_folder2 = os.path.join(reward_folder1, 'фото')
        if request.method == 'DELETE':
            # Удаление директории
            reward_folder = os.path.join(reward_folder2, str(id_image_participant))

            if os.path.exists(reward_folder):
                try:
                    shutil.rmtree(reward_folder)
                except Exception as err:
                    logger.warn('ошибка при удалении'+str(err))
                    # Проверяем, есть ли файлы в папке
                    if os.path.exists(reward_folder):
                        if os.listdir(reward_folder):
                            # Если папка содержит файлы, возвращаем ошибку
                            return jsonify({
                                'status': 'error',
                                'message': 'Не удалось удалить папку, так как она содержит файлы.'
                            }), 500
                        else:
                            # Если папка пуста, продолжаем выполнение
                            logger.debug('Папка пуста, продолжаем выполнение.')
                    else:
                        return jsonify({
                            'status': 'error',
                            'message': 'Ошибка. Папки не существует.'
                        }), 404
            else:
                if image_participant['image_url']:
                    return jsonify({'status': 'error', 'message': 'Директория не найдена'}), 404

            cursor.execute("DELETE FROM image_participant WHERE id = %s", (id_image_participant,))
            conn.commit()
            return jsonify({"status": "success", "message": "Фотография удалена"}), 200

        # проверка наличия файла
        if image_participant:
            new_url = image_participant.get('image_url')
        else:
            new_url = ''

        if 'file' in request.files:

            if id_image_participant != 0:
                file = request.files['file']
                old_name = None
                if image_participant:
                    old_name = image_participant['image_url']
                file_result, status_code = process_uploaded_file(file, id_image_participant, reward_folder2,
                                                                 old_name=old_name)
                if status_code != 200:
                    return jsonify(file_result), status_code
                new_url = file_result['new_url']
        else:
            return jsonify({"status": "error", "message": "Нет файла"}), 400

        logger.debug(new_url)

        if request.method == 'POST':

            # Значения для заполнения
            values = (
                id_participant,
                new_url
            )

            if id_image_participant != 0:
                values = (id_image_participant,) + values

            cursor.execute(f"""
                INSERT INTO image_participant 
                ({'id,' if id_image_participant != 0 else ''} participant_id, image_url) 
                VALUES ({'%s,' if id_image_participant != 0 else ''} %s, %s)""",
                           (values))
            new_id = cursor.lastrowid

            if 'file' in request.files:
                if id_image_participant == 0:
                    file = request.files['file']
                    file_result, status_code = process_uploaded_file(file, new_id, reward_folder2)
                    if status_code != 200:
                        conn.rollback()
                        return jsonify(file_result), status_code
                    new_url = file_result['new_url']
            else:
                conn.rollback()
                return jsonify({"status": "error", "message": "Нет файла"}), 400

            conn.commit()
            if id_image_participant == 0:
                cursor.execute('UPDATE image_participant SET image_url = %s WHERE id = %s', (new_url, new_id))
                conn.commit()
            if str(participant['is_visible']) == '1':
                send_notification_async(
                "🚨 Фотография участника была добавлена!\n\nПожалуйста, проверьте её и подтвердите добавление.")
            return jsonify({"status": "success", "message": "Фотография добавлена", "id": new_id}), 200

        elif request.method == 'PUT':
            last_url = image_participant['image_url']

            cursor.execute("""
                    UPDATE image_participant
                    SET
                        image_url = %s
                    WHERE id = %s and participant_id = %s
                """, (
                new_url,
                id_image_participant,
                id_participant
            ))
            conn.commit()
            logger.debug(f'last_url=`{last_url}`, new_url=`{new_url}`')
            if last_url != None:
                path_delete = os.path.join(UPLOAD_FOLDER[:6], last_url)
                if path_delete != os.path.join(UPLOAD_FOLDER[:6], new_url):
                    try:
                        os.remove(path_delete)
                    except FileNotFoundError:
                        logger.warn('файл не найден')
                        pass
                    except Exception as err:
                        logger.warn('ошибка при удалении -'+str(err))
                        pass
            if str(participant['is_visible']) == '1':
                send_notification_async(
                "🚨 Фотография участника была обновлена!\n\nПожалуйста, проверьте её и подтвердите обновление.")
            return jsonify({"status": "success", "message": "Фотография обновлена"}), 200
        else:
            return jsonify({'status': 'error', 'message': 'Метод не найден'}), 405

    except RequestEntityTooLarge:
        return jsonify(
            {'status': 'error', 'message': f'Файл превышает {MAX_CONTENT_LENGTH / (1024 * 1024)} МБ'}), 400
    except IntegrityError as e:
        if e.errno == 1062:  # Дублирование записи
            return jsonify({'status': 'error', 'message': 'Запись с таким значением уже существует'}), 400
        elif e.errno == 1452:  # Нарушение внешнего ключа
            return jsonify({'status': 'error', 'message': 'Нарушение связи. Родительской записи не существует'}), 400
        elif e.errno == 1048:  # NOT NULL нарушение
            return jsonify({'status': 'error', 'message': 'Обязательное поле не может быть пустым'}), 400
        else:
            logger.error(str(e))
            return jsonify({'status': 'error', 'message': f'Ошибка целостности данных'}), 400
    except Exception as e:
        logger.error(str(e))
        return jsonify({'status': 'error', 'message': f'произошла ошибка на сервере'}), 500

    finally:
        if 'cursor' in locals() and cursor:
            cursor.close()
        if 'conn' in locals() and conn:
            conn.close()
