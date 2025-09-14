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

@routes_bp.route('/reward/<int:id_participant>/<int:id_reward>', methods=['GET', 'POST', 'DELETE', 'PUT'])
def reward(id_participant, id_reward):
    '''
    Страница работы с наградами
    id_reward = 0 при:
        - request.method = POST заполнение auto_increment
        - request.method = GET поиск по id_participant, а не id_reward
    '''
    if id_reward < 0 or (id_reward == 0 and request.method not in ['POST', 'GET']):
        return jsonify({'status': 'error', 'message': 'Некорректный id'}), 400

    # Обработка GET без проверки session
    if request.method == 'GET':
        try:
            conn = connect_to_db()
            cursor = conn.cursor(dictionary=True)

            # можно добавить фильтр на видимость по участнику
            if id_reward == 0:
                cursor.execute("SELECT * FROM reward WHERE users_id = %s", (id_participant,))
                reward = cursor.fetchall()
            else:
                cursor.execute("SELECT * FROM reward WHERE id = %s", (id_reward,))
                reward = cursor.fetchone()

            if not reward:
                return jsonify({'status': 'error', 'message': 'Награда не найдена'}), 404

            return jsonify({"status": "success", "message": reward}), 200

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
        return jsonify({'status': 'error', 'message': 'Сначала водите'}), 401


    try:
        conn = connect_to_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM reward WHERE id = %s AND users_id = %s", (id_reward, id_participant))
        reward = cursor.fetchone()

        logger.debug(reward)
        if not reward and request.method != 'POST':
            return jsonify({'status': 'error', 'message': 'Не найдена награда'}), 404

        cursor.execute("SELECT * FROM participant WHERE id = %s", (id_participant,))
        participant = cursor.fetchone()

        if reward and request.method == 'POST':
            return jsonify({'status': 'error', 'message': 'Такая награда уже есть'}), 404

        if participant is None or participant['id_user_create'] != session['id']:
            return jsonify({'status': 'error', 'message': 'Попытка изменить чужие данные'}), 403

        reward_folder1 = os.path.join(UPLOAD_FOLDER, str(id_participant))
        reward_folder2 = os.path.join(reward_folder1, 'награды')
        if request.method == 'DELETE':
            # Удаление директории
            reward_folder = os.path.join(reward_folder2, str(id_reward))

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
                if reward['image_url']:
                    return jsonify({'status': 'error', 'message': 'Директория не найдена'}), 404

            cursor.execute("DELETE FROM reward WHERE id = %s", (id_reward,))
            conn.commit()
            return jsonify({"status": "success", "message": "Награда удалена"}), 200

        # проверка наличия файла
        if reward:
            new_url = reward.get('image_url')
        else:
            new_url = ''

        if 'file' in request.files and id_reward != 0:
            file = request.files['file']
            old_name = None
            if reward:
                old_name = reward['image_url']
            file_result, status_code = process_uploaded_file(file, id_reward, reward_folder2,
                                                             old_name=old_name)
            if status_code != 200:
                return jsonify(file_result), status_code
            new_url = file_result['new_url']

        logger.debug(new_url)

        if request.method == 'POST':

            # Значения для заполнения
            values = (
                id_participant,
                request.form.get('text_reward').strip() if request.form.get('text_reward') else None,  # text_reward
                new_url or None
            )

            if id_reward != 0:
                values = (id_reward,) + values
            logger.debug(f"test_001 {id_participant}, {request.form.get('text_reward')}, {new_url}")
            cursor.execute(f"""
                INSERT INTO reward 
                ({'id,' if id_reward != 0 else ''} users_id, text_reward, image_url) 
                VALUES ({'%s,' if id_reward != 0 else ''} %s, %s, %s)""",
                           (values))
            new_id = cursor.lastrowid

            if 'file' in request.files and id_reward == 0:
                file = request.files['file']
                file_result, status_code = process_uploaded_file(file, new_id, reward_folder2)
                if status_code != 200:
                    conn.rollback()
                    return jsonify(file_result), status_code
                new_url = file_result['new_url']

            conn.commit()
            if id_reward == 0:
                cursor.execute('UPDATE reward SET image_url = %s WHERE id = %s', (new_url, new_id))
                conn.commit()
            if str(participant['is_visible']) == '1':
                send_notification_async(
                "🚨 Награда участника была добавлена!\n\nПожалуйста, проверьте данные и подтвердите добавление.")
            return jsonify({"status": "success", "message": "Награда добавлена", "id": new_id}), 200

        elif request.method == 'PUT':
            last_url = reward['image_url']
            cursor.execute("""
                    UPDATE reward
                    SET
                        users_id = %s,
                        text_reward = %s,
                        image_url = %s
                    WHERE id = %s
                """, (
                id_participant,
                request.form.get('text_reward').strip() if request.form.get('text_reward') else None,  # text_reward
                new_url or None,
                id_reward
            ))
            conn.commit()
            logger.debug(f'last_url=`{last_url}`, new_url=`{new_url}`')
            if last_url != None:
                path_delete = os.path.join(UPLOAD_FOLDER[:6], last_url)
                if path_delete != os.path.join(UPLOAD_FOLDER[:6], new_url):
                    try:
                        os.remove(path_delete)
                        logger.debug(f'удалено `{path_delete}`')
                    except FileNotFoundError:
                        logger.warn('файл не найден')
                        pass
                    except Exception as err:
                        logger.warn('ошибка при удалении -'+str(err))
                        pass
            if str(participant['is_visible']) == '1':
                send_notification_async(
                "🚨 Награда участника была обновлена!\n\nПожалуйста, проверьте данные и подтвердите обновление.")
            return jsonify({"status": "success", "message": "Награда обновлена"}), 200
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

@routes_bp.route('/reward-image/<int:id_participant>/<int:id_reward>', methods=['DELETE'])
def delete_reward_image(id_participant, id_reward):
    """Удаление фотографии у награды"""
    try:
        # Подключение к базе данных
        conn = connect_to_db()
        cursor = conn.cursor(dictionary=True)
        session = get_session()

        # Проверка аутентификации пользователя
        if 'id' not in session:
            return jsonify({'status': 'error', 'message': 'Сначала войдите'}), 401


        # Проверка существования награды
        cursor.execute('SELECT * FROM reward WHERE id = %s', (id_reward,))
        reward = cursor.fetchone()

        if not reward:
            return jsonify({'status': 'error', 'message': 'Не найдена награда'}), 404

        cursor.execute('SELECT * FROM participant WHERE id = %s', (reward['users_id'],))
        participant = cursor.fetchone()
        logger.debug(f'{reward}, {participant}')
        if participant:
            # Проверка права пользователя на изменение данных
            if participant['id_user_create'] != session['id']:
                return jsonify({'status': 'error', 'message': 'Попытка изменить чужие данные'}), 403
        else:
            return jsonify({'status': 'error', 'message': 'Участник не найден'}), 404
        logger.debug(reward['image_url'])
        # Проверка наличия изображения
        if not reward['image_url']:
            return jsonify({'status': 'error', 'message': 'Изображение не найдено'}), 404

        # Удаление файла из файловой системы
        reward_image_path = os.path.join("static", reward['image_url'])

        logger.debug(f'{reward_image_path}, {os.path.exists(reward_image_path)}')

        if os.path.exists(reward_image_path):
            os.remove(reward_image_path)  # Удаляем файл

        # Удаление ссылки на изображение из базы данных
        cursor.execute('UPDATE reward SET image_url = NULL WHERE id = %s', (id_reward,))
        conn.commit()

        return jsonify({'status': 'success', 'message': 'Изображение успешно удалено.'})

    except Exception as e:
        if conn:
            conn.rollback()  # Откатываем транзакцию в случае ошибки
        logger.error(str(e))
        return jsonify({'status': 'error', 'message': "Ошибка на сервере"}), 500

    finally:
        if 'cursor' in locals() and cursor:
            cursor.close()
        if 'conn' in locals() and conn:
            conn.close()
