from . import routes_bp, logger  # Импортируем Blueprint
from db import connect_to_db
from auth import get_session

from flask import render_template, jsonify


@routes_bp.route('/hero/<int:id_hero>', methods=['GET'])
def hero(id_hero):
    """Отдельная страница участника"""
    try:
        conn = connect_to_db()
        cursor = conn.cursor(dictionary=True)
        session = get_session()

        # 1. Получаем основную информацию о герое
        query_participant = "SELECT * FROM participant WHERE id = %s;"
        cursor.execute(query_participant, (id_hero,))
        participant_data = cursor.fetchone()

        if not participant_data or (participant_data['is_visible'] == False and (session.get('id') != participant_data['id_user_create'])):
            if id_hero==0:
                return 'участника нет в базе данных сайта', 404
            return 'участник не найден', 404

        # 2. Получаем фотографии участника
        query_images = "SELECT * FROM image_participant WHERE participant_id = %s;"
        cursor.execute(query_images, (id_hero,))
        images = cursor.fetchall()

        # 3. Получаем награды участника
        query_rewards = "SELECT * FROM reward WHERE users_id = %s;"
        cursor.execute(query_rewards, (id_hero,))
        rewards = cursor.fetchall()

        return render_template('hero.html', participant=participant_data, images=images, rewards=rewards)
    except Exception as err:
        logger.error(str(err))
        return jsonify({"status":"error", "message":"ошибка на сервере"}), 500
