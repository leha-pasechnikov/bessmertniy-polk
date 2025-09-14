from . import routes_bp, logger  # Импортируем Blueprint
from db import connect_to_db
from auth import get_session

from flask import render_template, jsonify, redirect, url_for


@routes_bp.route('/table_graduates/<int:id_table>', methods=['GET'])
def table_graduates(id_table):
    """Отдельная страница выпускников по годам"""
    try:
        session = get_session()
        if session.get('id') == None:
            return redirect(url_for('routes.login'))  # Перенаправление на главную страницу

        conn = connect_to_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM release_graduate WHERE id = %s;", (id_table,))
        release_graduate = cursor.fetchone()

        if not release_graduate:
            return 'выпускников нет в базе данных сайта', 404

        if release_graduate['is_visible'] == False:
            return 'выпускники не найдены', 404

        cursor.execute(
            "SELECT mg.id as id, mg.release_id, mg.header, mg.footer, mg.created_at, dg.id as dg_id, dg.table_id, dg.name, dg.date_birthday, dg.enrollment, dg.allocation FROM metadata_graduate mg join data_graduate dg on dg.table_id = mg.id WHERE mg.release_id = %s;",
            (id_table,))
        metadata_graduate = cursor.fetchall()

        if not metadata_graduate:
            return 'выпускников на этот период ещё нет', 200

        last_id = metadata_graduate[0]['id']
        num = 0
        graduates_data = [
            {
                "id": last_id,
                "header": metadata_graduate[0]['header'],
                "footer": metadata_graduate[0]['footer'],
                "data": []
            }]

        for i in metadata_graduate:
            if last_id != i['id']:
                last_id = i['id']
                num += 1
                graduates_data.append(
                    {
                        "id": last_id,
                        "header": i['header'] or "",
                        "footer": i['footer'] or "",
                        "data": []
                    })

            graduates_data[num]['data'].append(
                {
                    "name": i['name'] or "",
                    "date_birthday": i['date_birthday'].strftime("%d.%m.%Y") or "",
                    "enrollment": i['enrollment'] or "",
                    "allocation": i['allocation'] or ""
                })
        return render_template('table_graduates.html', graduates_data=graduates_data, name_page=release_graduate['name'])

    except Exception as err:
        logger.error(str(err))
        return jsonify({"status": "error", "message": "ошибка на сервере"}), 500
    finally:
        if 'cursor' in locals() and cursor:
            cursor.close()
        if 'conn' in locals() and conn:
            conn.close()
