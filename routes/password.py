from . import routes_bp, logger  # Импортируем Blueprint
from db import connect_to_db
from pochta import send_mail
from config import PASSWORD_SALT
from auth import insert_token_session, delete_token_session, get_token_session
import bcrypt

from flask import render_template, request, redirect, url_for, jsonify, flash, current_app, session


@routes_bp.route('/forget_password', methods=['GET'])
def forget_password():
    """Страница сброса пароля"""
    return render_template('forget_password.html')


@routes_bp.route('/reset_password', methods=['POST'])
def reset_password():
    """
    Отправка на почту письма с ссылкой на сброс пароля.
    """
    logger.debug('reset_password')
    try:
        # Инициализация необходимых компонентов
        serializer = current_app.serializer
        conn = connect_to_db()
        cursor = conn.cursor()
        data = request.form
        logger.debug(f'123 {data}')
        if not data or 'login' not in data:
            return jsonify(
                {'message': 'Неверный формат запроса. Поле "login" обязательно.', 'status': 'error'}), 400

        login = data.get('login')

        # Поиск email пользователя по логину
        cursor.execute('SELECT pochta FROM users WHERE login = %s', (login,))
        result = cursor.fetchone()  # Используем fetchone, так как ожидается одна запись
        logger.debug(result)
        if not result:
            return jsonify({'message': f'Пользователь с логином "{login}" не найден.', 'status': 'error'}), 404

        email = result[0]

        # Генерация токена
        token = serializer.dumps(email, salt=PASSWORD_SALT)
        insert_token_session(token)

        reset_url = url_for('routes.reset_password_token', token=token, _external=True)
        logger.debug(f'{reset_url}, {email}')

        at_index = email.rfind('@')
        if len(email) >= 3:
            email_send = email[:3] + '***' + email[at_index:]
        else:
            email_send = email
        logger.debug(email_send)

        # Отправка письма
        if not send_mail(reset_url, [email]):
            return jsonify({'message': f'Ошибка отправки письма на почту {email_send}.', 'status': 'error'}), 500

        return jsonify({
            'message': f'Инструкции по восстановлению пароля были отправлены на {email_send}.',
            'status': 'success'
        }), 200

    except Exception as e:
        logger.error(f'Ошибка при обработке запроса на сброс пароля: {str(e)}')
        return jsonify({'message': 'Произошла ошибка на сервере.', 'status': 'error'}), 500

    finally:
        # Закрытие соединения с базой данных
        if 'cursor' in locals() and cursor:
            cursor.close()
        if 'conn' in locals() and conn:
            conn.close()


# Маршрут для проверки токена и сброса пароля
@routes_bp.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_password_token(token):
    """Страница со сменой пароля"""
    logger.debug('reset_password_token')
    serializer = current_app.serializer
    if request.method == 'GET':
        session_token = get_token_session()
        if session_token != token:
            flash('Ссылка недействительна или уже использована', 'danger')
            return redirect(url_for('routes.forget_password'))

        try:
            email = serializer.loads(token, salt=PASSWORD_SALT, max_age=600)  # Токен действует 10 минут
            logger.debug(email)
            return render_template('new_password.html', token=token)
        except:
            flash('Срок действия токена истёк', 'danger')
            return redirect(url_for('routes.forget_password'))

    elif request.method == 'POST':
        try:
            email = serializer.loads(token, salt=PASSWORD_SALT, max_age=600)  # Токен действует 10 минут
            data = request.get_json()  # Получить JSON-данные
            new_password = data.get('password')

            if not new_password:
                return jsonify({'message': 'Пароль отсутствует', "status": "error"}), 400

            if len(new_password) < 8:
                return jsonify({'message': 'Пароль должен быть длиннее 8 символов', "status": "error"}), 400

            with connect_to_db() as conn, conn.cursor(dictionary=True) as cursor:
                logger.debug(f'{new_password}, {email}')

                cursor.execute('SELECT password FROM users WHERE pochta = %s', (email,))
                user = cursor.fetchone()
                if not user:
                    return jsonify({'message': 'Пользователь не найден', "status": "error"}), 404


                new_hashed_password = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())
                cursor.execute('update users set password = %s where pochta = %s', (new_hashed_password, email))
                conn.commit()

                delete_token_session()
                return jsonify({'message': 'Пароль успешно изменён', "status": "success"}), 200
        except Exception as e:
            logger.error(f'Ошибка на сервере: {str(e)}')
            flash('Срок действия токена истёк', 'danger')
            return jsonify({'status': 'error', 'message': 'Произошла ошибка на сервере'}), 500
