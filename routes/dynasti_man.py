from . import routes_bp, logger  # Импортируем Blueprint
from db import connect_to_db
from auth import get_session

from flask import render_template, jsonify


@routes_bp.route('/dynasti_man/<int:id_dynasti_man>', methods=['GET'])
def dynasti_man(id_dynasti_man):
    """Отдельная страница участника династии"""
    try:
        conn = connect_to_db()
        cursor = conn.cursor(dictionary=True)
        session = get_session()

        query_dynasti_man = "SELECT * FROM dynasti_man WHERE id = %s;"
        cursor.execute(query_dynasti_man, (id_dynasti_man,))
        dynasti_man_data = cursor.fetchone()

        if not dynasti_man_data:
            return 'участника нет в базе данных сайта', 404
        if dynasti_man_data['is_visible'] == False and (session.get('id') != dynasti_man_data['id_user_create']):
            return 'участник не найден', 404

        return render_template('dynasti_man.html', dynasti_man=dynasti_man_data)

    except Exception as err:
        logger.error(str(err))
        return jsonify({"status":"error", "message":"ошибка на сервере"}), 500
    finally:
        if 'cursor' in locals() and cursor:
            cursor.close()
        if 'conn' in locals() and conn:
            conn.close()