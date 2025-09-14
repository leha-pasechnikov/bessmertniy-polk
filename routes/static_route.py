from . import routes_bp
from flask import send_from_directory

@routes_bp.route('/static/<path:filename>')
def serve_static(filename):
    """Раздача файлов"""
    return send_from_directory('static', filename)


@routes_bp.route('/js/<path:filename>')  # из-за того что какая-то ошибка при url_for('static'...
def custom_static_js(filename):
    """Раздача JS файлов"""
    return send_from_directory('static/js', filename, mimetype='application/javascript')

