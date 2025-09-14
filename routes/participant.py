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


@routes_bp.route('/participant/<int:id_participant>', methods=['GET', 'POST', 'DELETE', 'PUT'])
def participant(id_participant):
    logger.debug(f'participant >>> {id_participant}')
    """Страница для работы с учасниками"""
    if id_participant < 0 or (id_participant == 0 and request.method != 'POST'):
        return jsonify({'status': 'error', 'message': 'Некорректный id'}), 400

    # Обработка GET без проверки session
    if request.method == 'GET':
        try:
            conn = connect_to_db()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM participant WHERE id = %s", (id_participant,))
            participant = cursor.fetchone()

            if not participant:
                return jsonify({'status': 'error', 'message': 'Не найден участник'}), 404

            # Проверяем, можно ли показывать участника
            if participant['is_visible'] or ('id' in session and participant['id_user_create'] == session['id']):
                return jsonify({"status": "success", "message": participant}), 200
            else:
                return jsonify({'status': 'success', 'message': 'Участник скрыт'}), 201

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

        cursor.execute("SELECT * FROM participant WHERE id = %s", (id_participant,))
        participant = cursor.fetchone()

        logger.debug(f'participant= {participant}')
        if not participant and request.method != 'POST':
            return jsonify({'status': 'error', 'message': 'Не найден участник'}), 404

        if participant and request.method == 'POST':
            return jsonify({'status': 'error', 'message': 'Такой участник уже есть'}), 404

        if request.method != 'POST' and participant['id_user_create'] != session['id']:
            return jsonify({'status': 'error', 'message': 'Попытка изменить чужие данные'}), 403

        if request.method == 'DELETE':

            # Удаление директории
            reward_folder = os.path.join(UPLOAD_FOLDER, str(id_participant))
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
                if participant['main_image_url']:
                    return jsonify({'status': 'error', 'message': 'Директория не найдена'}), 404

            cursor.execute("DELETE FROM participant WHERE id = %s", (id_participant,))
            conn.commit()
            return jsonify({"status": "success", "message": "Участник удалён"}), 200

        # проверка наличия файла
        if participant:
            new_url = participant.get('main_image_url')
        else:
            new_url = ''

        logger.debug('new_url')
        if 'file' in request.files and id_participant != 0:
            file = request.files['file']
            old_name = None
            if participant:
                logger.debug(f'real={participant}')
                old_name = participant['main_image_url']
            logger.debug(f'old_name param={old_name}')
            file_result, status_code = process_uploaded_file(file, id_participant, UPLOAD_FOLDER,
                                                             old_name=old_name)
            logger.debug(f'13 {file_result} {status_code}')

            if status_code != 200:
                return jsonify(file_result), status_code
            new_url = file_result['new_url']

        logger.debug(new_url)

        if request.method == 'POST':
            logger.debug(request.form)
            # Значения для заполнения
            values = (
                session['id'],  # id_user_create
                request.form.get('familia').strip() if request.form.get('familia') else None,  # familia
                request.form.get('ima').strip() if request.form.get('ima') else None,  # ima
                request.form.get('otchestvo').strip() if request.form.get('otchestvo') else None,  # otchestvo
                request.form.get('birth_date').strip() if request.form.get('birth_date') else None,  # birth_date
                request.form.get('birth_place').strip() if request.form.get('birth_place') else None,  # birth_place
                request.form.get('dearth_date').strip() if request.form.get('dearth_date') else None,  # dearth_date (если пусто, используем None)
                request.form.get('dearth_place').strip() if request.form.get('dearth_place') else None,  # dearth_place
                request.form.get('study').strip() if request.form.get('study') else None,  # study
                request.form.get('military_units').strip() if request.form.get('military_units') else None,  # military_units
                request.form.get('combat_operations').strip() if request.form.get('combat_operations') else None,  # combat_operations
                request.form.get('military_burial').strip() if request.form.get('military_burial') else None,  # military_burial
                request.form.get('user_history').strip() if request.form.get('user_history') else None,  # user_history
                new_url or None,  # main_image_url
                request.form.get('is_graduate'),  # is_graduate
            )
            if id_participant != 0:
                values = (id_participant,) + values

            cursor.execute(f"""
                INSERT INTO participant 
                ({'id,' if id_participant != 0 else ''} id_user_create, familia, ima, otchestvo, birth_date, birth_place, 
                dearth_date, dearth_place, study, military_units, combat_operations, 
                military_burial, user_history, main_image_url, is_graduate) 
                VALUES ({'%s,' if id_participant != 0 else ''} %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                           (values))
            new_id = cursor.lastrowid

            if 'file' in request.files and id_participant == 0:
                file = request.files['file']
                file_result, status_code = process_uploaded_file(file, new_id, UPLOAD_FOLDER)
                if status_code != 200:
                    conn.rollback()
                    return jsonify(file_result), status_code
                new_url = file_result['new_url']

            conn.commit()
            if id_participant == 0:
                cursor.execute('UPDATE participant SET main_image_url = %s WHERE id = %s', (new_url, new_id))
                conn.commit()
            send_notification_async(
                "🚨 Новый участник был добавлен!\n\nПожалуйста, проверьте данные и подтвердите регистрацию.")
            return jsonify({"status": "success", "message": "Участник добавлен", "id": new_id}), 200

        elif request.method == 'PUT':
            last_url = participant['main_image_url']

            cursor.execute("""
                    UPDATE participant
                    SET
                        familia = %s,
                        ima = %s,
                        otchestvo = %s,
                        birth_date = %s,
                        birth_place = %s,
                        dearth_date = %s,
                        dearth_place = %s,
                        study = %s,
                        military_units = %s,
                        combat_operations = %s,
                        military_burial = %s,
                        user_history = %s,
                        main_image_url = %s,
                        is_graduate = %s,
                        is_visible = False
                    WHERE id = %s
                """, (
                request.form.get('familia').strip() if request.form.get('familia') else None,  # familia
                request.form.get('ima').strip() if request.form.get('ima') else None,  # ima
                request.form.get('otchestvo').strip() if request.form.get('otchestvo') else None,  # otchestvo
                request.form.get('birth_date').strip() if request.form.get('birth_date') else None,  # birth_date
                request.form.get('birth_place').strip() if request.form.get('birth_place') else None,  # birth_place
                request.form.get('dearth_date').strip() if request.form.get('dearth_date') else None,  # dearth_date (если пусто, используем None)
                request.form.get('dearth_place').strip() if request.form.get('dearth_place') else None,  # dearth_place
                request.form.get('study').strip() if request.form.get('study') else None,  # study
                request.form.get('military_units').strip() if request.form.get('military_units') else None,  # military_units
                request.form.get('combat_operations').strip() if request.form.get('combat_operations') else None,  # combat_operations
                request.form.get('military_burial').strip() if request.form.get('military_burial') else None,  # military_burial
                request.form.get('user_history').strip() if request.form.get('user_history') else None,  # user_history
                new_url or None,  # main_image_url
                request.form.get('is_graduate'),
                id_participant,  # id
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
                send_notification_async("🚨 Участник был обновлён!\n\nПросьба проверить изменения. ")
            return jsonify({"status": "success", "message": "Участник обновлён"}), 200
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
            logger.error('ошибка при удалении -' + str(e))
            return jsonify({'status': 'error', 'message': f'Ошибка целостности данных'}), 400
    except Exception as e:
        logger.error('ошибка на сервере -' + str(e))
        return jsonify({'status': 'error', 'message': f'произошла ошибка на сервере'}), 500

    finally:
        if 'cursor' in locals() and cursor:
            cursor.close()
        if 'conn' in locals() and conn:
            conn.close()

@routes_bp.route('/main-image/<int:id_participant>', methods=['DELETE'])
def delete_main_image(id_participant):
    """Удаление изображение у участника"""
    try:
        # Подключение к базе данных
        conn = connect_to_db()
        cursor = conn.cursor(dictionary=True)
        session = get_session()
        # Проверка аутентификации пользователя
        if 'id' not in session:
            return jsonify({'status': 'error', 'message': 'Сначала войдите'}), 401


        # Проверка существования награды
        cursor.execute('SELECT * FROM participant WHERE id = %s', (id_participant,))
        participant = cursor.fetchone()

        if not participant:
            return jsonify({'status': 'error', 'message': 'Не найден участник'}), 404

        logger.debug(participant)

        if participant:
            # Проверка права пользователя на изменение данных
            if participant['id_user_create'] != session['id']:
                return jsonify({'status': 'error', 'message': 'Попытка изменить чужие данные'}), 403
        else:
            return jsonify({'status': 'error', 'message': 'Участник не найден'}), 404

        # Проверка наличия изображения
        if not participant['main_image_url']:
            return jsonify({'status': 'error', 'message': 'Изображение не найдено'}), 404

        # Удаление файла из файловой системы
        participant_image_path = os.path.join("static", participant['main_image_url'])

        logger.debug(participant_image_path)

        if os.path.exists(participant_image_path):
            os.remove(participant_image_path)  # Удаляем файл
        else:
            return jsonify({'status': 'error', 'message': 'Файл не найден'}), 404

        # Удаление ссылки на изображение из базы данных
        cursor.execute('UPDATE participant SET main_image_url = NULL WHERE id = %s', (id_participant,))
        conn.commit()

        return jsonify({'status': 'success', 'message': 'Главное изображение успешно удалено.'})

    except Exception as e:
        if conn:
            conn.rollback()  # Откатываем транзакцию в случае ошибки
        logger.error('ошибка на сервере -' + str(e))
        return jsonify({'status': 'error', 'message': "Ошибка на сервере"}), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()