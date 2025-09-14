from . import routes_bp
from flask_wtf.csrf import CSRFError
from flask import render_template

@routes_bp.errorhandler(403)
def forbidden_error(error):
    """403 ошибка прав"""
    return render_template('403.html'), 403

@routes_bp.errorhandler(CSRFError)
def csrf_error(error):
    """Ошибка CSRF"""
    return "Ошибка CSRF! Проверьте токен.", 400
