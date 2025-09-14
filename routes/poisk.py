from . import routes_bp, logger   # Импортируем Blueprint
from db import connect_to_db

from flask import jsonify, request

@routes_bp.route('/poisk/participant', methods=['POST'])
def poisk():
    """Страница поиска участников"""
    try:
        data = request.get_json()
        start_id = data.get('start_id')
        limit_id = data.get('limit_id')
        kategory = data.get('kategory')
        order_kategory = data.get('order_kategory')


        if start_id < 0 or limit_id <= 0:
            return jsonify({'status': 'error', 'message': 'Некорректный id'}), 401
        if limit_id > 20:  # максимальное количество загружаемых фоток
            return jsonify({'status': 'error', 'message': 'Слишком большой запрос'}), 401

        conn = connect_to_db()
        cursor = conn.cursor(dictionary=True)

        allowed_columns = ['familia', 'ima', 'otchestvo', 'id', 'is_graduate']
        query = '''SELECT id, familia, ima, otchestvo, main_image_url FROM participant'''
        params = []

        query_like = []
        if not (order_kategory in allowed_columns):
            return jsonify({'status': 'error', 'message': 'Категория сортировки не найдена'}), 401

        for key, value in kategory.items():
            if key in allowed_columns:
                query_like.append(f'{key} LIKE %s')
                if type(value) == str:
                    params.append(f'%{value.strip()}%')
                else:
                    params.append(f'%{value}%')
            else:
                return jsonify({'status': 'error', 'message': 'Категория поиска не найдена'}), 401

        query += ' WHERE '
        if query_like:
            query += " AND ".join(query_like) + ' AND '

        query += f'''{order_kategory} >{'=' if start_id == 0 else ''} (SELECT {order_kategory} from participant WHERE id = COALESCE(
			(SELECT id FROM participant WHERE id = %s LIMIT 1),
			(SELECT id FROM participant ORDER BY {order_kategory} LIMIT 1)
		)
		) AND is_visible = TRUE ORDER BY {order_kategory}, id LIMIT %s'''
        params.extend([start_id, limit_id])
        logger.debug(f'query = {query}')
        logger.debug(f'params = {params}')
        cursor.execute(query, params)
        participant_data = cursor.fetchall()
        logger.debug(participant_data)


    except Exception as e:
        logger.error(str(e))
        return jsonify({'status': 'error', 'message': f'произошла ошибка на сервере'}), 500

    finally:
        if 'cursor' in locals() and cursor:
            cursor.close()
        if 'conn' in locals() and conn:
            conn.close()

    return jsonify({"status": "success", "message": participant_data}), 200
