from . import routes_bp  # Импортируем Blueprint
from flask import render_template

@routes_bp.route('/')
def home():
    """Главная страница"""
    return render_template('index.html')


@routes_bp.route('/index', methods=['GET'])
def index():
    """Главная страница"""
    return render_template('index.html')


@routes_bp.route('/add_info', methods=['GET'])
def add_info():
    """Страница добавления участника"""
    return render_template('add_info.html')

@routes_bp.route('/dynasty', methods=['GET'])
def dynasty():
    """Страница династий"""
    return render_template('dynasty.html')

@routes_bp.route('/educational', methods=['GET'])
def educational():
    """Страница образовательных организаций"""
    return render_template('educational.html')


@routes_bp.route('/graduates', methods=['GET'])
def graduates():
    """Страница выпускников"""
    return render_template('graduates.html')


@routes_bp.route('/heroes', methods=['GET'])
def heroes():
    """Страница героев"""
    return render_template('heroes.html')

@routes_bp.route('/get-pismo', methods=['GET'])
def get_pismo():
    """Страница с письмом"""
    return render_template('pismo.html')

@routes_bp.route('/tables', methods=['GET'])
def tables():
    """Страница с с выбором участников"""
    return render_template('tables.html')

