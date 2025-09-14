from . import routes_bp, logger   # Импортируем Blueprint
from db import connect_to_db
from auth import login_user, logout_user, get_session

from flask import render_template, request, redirect, url_for, jsonify
import bcrypt

@routes_bp.route('/logout')
def logout():
    """Выход из сессии"""
    logout_user()
    return redirect(url_for('routes.login'))

@routes_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Страница входа"""
    if request.method == 'POST':
        try:
            with connect_to_db() as conn, conn.cursor(dictionary=True) as cursor:
                login = request.form['login']
                password = request.form['password']

                if not login or not password:
                    return jsonify({'status': 'error', 'message': 'Пожалуйста, заполните все поля'}), 400


                cursor.execute('SELECT id, is_admin, password FROM users WHERE login = %s', (login, ))
                user = cursor.fetchone()
                if user:
                    if bcrypt.checkpw(password.encode('utf-8'), user['password'].encode('utf-8')):
                        login_user(user['id'], user['is_admin'])
                        return redirect(url_for('routes.index'))  # Перенаправление на главную страницу

                return jsonify({'status': 'error', 'message': 'неверный логин или пароль'}), 401

        except Exception as e:
            logger.error(str(e))
            return jsonify({'status': 'error', 'message': f'Произошла ошибка на сервере'}), 500

    elif request.method == 'GET':
        return render_template('login.html')

@routes_bp.route('/personal', methods=['GET'])
def personal():
    """Страница личного кабинета"""
    session = get_session()
    if not ('id' in session):
        return jsonify({'status': 'error', 'message': 'Пользователя не найден'}), 401

    user_data = []
    participant = []
    try:
        conn = connect_to_db()
        cursor = conn.cursor(dictionary=True)
        if session['is_admin'] == False:
            # Получение данных пользователя
            cursor.execute("SELECT familia, ima, otchestvo, pochta FROM users WHERE id = %s", (session['id'],))
            user_data = cursor.fetchone()
        elif session['is_admin'] == True:
            cursor.execute("SELECT familia, ima, otchestvo FROM users WHERE id = %s", (session['id'],))
            user_data = cursor.fetchone()

        if user_data == []:
            logout_user()
            return jsonify({'status': 'error', 'message': 'Пользователь не найден'}), 401

        # Получение участников, которых добавил пользователь
        cursor.execute("SELECT familia,ima,otchestvo,id, main_image_url FROM participant WHERE id_user_create = %s order by familia", (session['id'],))
        participant = cursor.fetchall()

    except Exception as e:
        logger.error(str(e))
        return jsonify({'status': 'error', 'message': f'произошла ошибка на сервере'}), 500

    finally:
        if 'cursor' in locals() and cursor:
            cursor.close()
        if 'conn' in locals() and conn:
            conn.close()

    return render_template('personal.html', user=user_data, participant=participant)