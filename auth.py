from flask import session
from datetime import datetime

def login_user(user_id, is_admin=False):
    """Добавляет ID пользователя в сессию."""
    session['id'] = user_id
    session['is_admin'] = is_admin

def logout_user():
    """Удаляет ID пользователя из сессии."""
    session.clear()

def get_session():
    """Возвращает текущую сессию пользователя."""
    return session

def insert_token_session(token):
    """Добавляет token со сбросом пароля в сессию пользователя."""
    session['reset_token']=token
    session['reset_token_time'] = datetime.utcnow().timestamp()

def delete_token_session():
    """Удаляет token со сбросом пароля в сессию пользователя."""
    session.pop('reset_token', None)
    session.pop('reset_token_time', None)

def get_token_session():
    """Возвращает token со сбросом пароля в сессию пользователя."""
    token_time = session.get('reset_token_time')
    now = datetime.utcnow().timestamp()
    if not token_time or now - token_time > 600:  # 600 секунд = 10 минут
        delete_token_session()

    return session.get('reset_token')