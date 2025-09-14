import asyncio
import json
import time
from aiogram import Bot, Dispatcher, types
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, InputMediaPhoto, \
    FSInputFile, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import Command
from datetime import datetime
import mysql.connector
import os
import shutil
import sqlite3
import logging
import sys

# Добавляем корень проекта в путь
project_app = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(project_app)

from config import *

project_root = os.path.dirname(os.path.abspath(__file__))
print(project_root)
# Настройка логирования
logging.basicConfig(
    level=logging.WARNING,  # DEBUG для максимальной подробности WARNING обычно
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.FileHandler(os.path.join(project_root, "telegram.log")),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger()

# путь до бд телеграмма
DB_PATH = os.path.join(project_root, 'telegram_database.db')

# путь до static папки сайта
parent_folder_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_PATH = os.path.join(parent_folder_path, 'static')

def get_db_connection():
    return sqlite3.connect(DB_PATH)


if not os.path.exists(DB_PATH):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.executescript('''  
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL UNIQUE,
        username TEXT NOT NULL,
        user_spam_attempts INTEGER DEFAULT 0,
        ban_time INTEGER DEFAULT 0,
        ban_status INTEGER DEFAULT 0
    );
    
    CREATE TABLE IF NOT EXISTS requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        id_users INTEGER NOT NULL,
        text_message TEXT NOT NULL,
        is_decide INTEGER DEFAULT 0,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (id_users) REFERENCES users(id) ON DELETE CASCADE ON UPDATE CASCADE
    );
    ''')
    conn.commit()
    conn.close()
    logging.critical(f'база данных {DB_PATH} создана')
conn = get_db_connection()
cursor = conn.cursor()
TOKEN = TOKEN_TELEGRAMM
ADMIN_ID = ADMIN_ID_TELEGRAMM

bot = Bot(token=TOKEN)
dp = Dispatcher()

MAIN_KEYBOARD = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="/get_appeal 📩"), KeyboardButton(text="/get_participant 🪖")],
        [KeyboardButton(text="/help ⚙️")]
    ],
    resize_keyboard=True,  # Уменьшаем кнопки под экран
    one_time_keyboard=False,  # Кнопки остаются видимыми
    input_field_placeholder="Выберите действие..."  # Подсказка в поле ввода
)

VISIBLE_REQUESTS_FILE = os.path.join(project_root, 'visible_requests.json')

if not os.path.exists(VISIBLE_REQUESTS_FILE):
    with open(VISIBLE_REQUESTS_FILE, "w", encoding="utf-8") as file:
        json.dump({}, file, ensure_ascii=False, indent=4)
    logging.critical(f"Файл {VISIBLE_REQUESTS_FILE} создан.")

# Загрузка данных
try:
    with open(VISIBLE_REQUESTS_FILE, 'r', encoding='utf-8') as file:
        visible_requests = json.load(file)
except FileNotFoundError:
    visible_requests = {}

# Словарь для хранения времени последнего запроса от каждого пользователя
user_limits = {}


def save_visible_requests():
    with open(VISIBLE_REQUESTS_FILE, 'w', encoding='utf-8') as file:
        json.dump(visible_requests, file, ensure_ascii=False, indent=4)


def fetchall_dict(many):
    if many:
        return [dict(zip([column[0] for column in cursor.description], row)) for row in cursor.fetchall()]
    res = cursor.fetchone()
    return dict(zip([column[0] for column in cursor.description], res)) if res else None


def rate_limit(limit=30, show=True, max_attempts=15, too_often=1):
    '''
    Ограничивает частоту сообщений от пользователей, чтобы предотвратить спам.

    :param limit: Количество секунд, в течение которых пользователь может отправлять сообщения
    (по истечении этого времени лимит сбрасывается).
    :param show: Указывает, показывать ли уведомления пользователю о превышении лимита.
    :param max_attempts: Максимальное количество попыток спама до блокировки пользователя.
    :param too_often: Количество сообщений, после которого начинается учет попыток спама.
    '''

    def decorator_limit(func):
        async def wrapper(message: Message, bot: Bot):
            user_id = str(message.from_user.id)
            logging.debug(f'rate_limit {user_id}')
            now = time.time()

            cursor.execute("SELECT * FROM users where user_id = ?", (user_id,))
            users = fetchall_dict(many=False)

            if users is None:
                username = message.from_user.username
                cursor.execute("INSERT INTO users (user_id,username) VALUES (?,?)",
                               (user_id, username))
                conn.commit()
                users = {'id': cursor.lastrowid, 'user_id': user_id, 'username': username, 'user_spam_attempts': 0,
                         'ban_status': 0, 'ban_time': 0}

            if users['ban_status'] != 0:
                ban_time = users['ban_time']
                if now < ban_time:
                    remaining_time = ban_time - now
                    await message.answer(f"❌ Вы заблокированы на {remaining_time:.1f} секунд.")
                    return
                if ban_time == -1:
                    await message.answer(f"❌ Вы заблокированы навсегда за многократные попытки спама")
                    return
                else:
                    cursor.execute("UPDATE users SET ban_time = 0 where id = ?", (users['id'],))
                    conn.commit()

            # Проверка на лимит сообщений
            if now - user_limits.get(user_id, {}).get('time', 0) < limit:
                logging.debug(f'rate_limit limit {user_id}')

                if user_id in user_limits:
                    user_limits[user_id]['count'] += 1
                else:
                    user_limits[user_id] = {'time': now, 'count': 1}

                if user_limits[user_id]['count'] >= too_often:
                    logging.debug(f'rate_limit too_often {user_id}')

                    cursor.execute("UPDATE users SET user_spam_attempts = ? where id = ?",
                                   (users['user_spam_attempts'] + 1, users['id']))
                    conn.commit()

                    # Если попыток слишком много, блокируем пользователя
                    if users['user_spam_attempts'] + 1 >= max_attempts and users['user_id'] != ADMIN_ID:
                        if users['ban_status'] == 0:
                            cursor.execute(
                                "UPDATE users SET ban_time = ?, ban_status = ?, user_spam_attempts = 0  where id = ?",
                                (now + 60 * 60 * 24, 1, users['id']))
                            await message.answer("🚫 Вы были заблокированы на 1 день за спам.")
                            logging.info(f"{users['id']} - спам 1 день")
                        elif users['ban_status'] == 1:
                            cursor.execute(
                                "UPDATE users SET ban_time = ?, ban_status = ?, user_spam_attempts = 0  where id = ?",
                                (now + 60 * 60 * 24 * 7, 2, users['id']))
                            await message.answer("🚫 Вы были заблокированы на 1 неделю за повторный спам.")
                            logging.info(f"{users['id']} - спам 1 неделя")
                        elif users['ban_status'] == 2:
                            # Блокировка навсегда
                            cursor.execute(
                                "UPDATE users SET ban_time = ?, ban_status = ?, user_spam_attempts = 0  where id = ?",
                                (-1, 3, users['id']))
                            await message.answer("🚫 Вы были заблокированы навсегда за постоянный спам.")
                            logging.info(f"{users['id']} - спам навсегда")

                        conn.commit()
                        return

                    # Показ уведомления
                    if show:
                        if users['ban_status'] == 3:
                            await message.answer(f"Вам больше не доступен бот")
                        else:
                            await message.answer(
                                f"❌ Слишком часто! Подождите {limit - (now - user_limits.get(user_id, {}).get('time', 0)):.1f} сек.")
                    return
            else:
                user_limits[user_id] = {'time': now, 'count': 0}

            cursor.execute(
                "UPDATE users SET user_spam_attempts = 0 where user_id = ?",
                (user_id,))
            conn.commit()
            return await func(message, bot)

        return wrapper

    return decorator_limit


def connect_to_db():
    return mysql.connector.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DATABASE
    )


@dp.message(Command("start"))
async def start(message: Message):
    if message.from_user.id == ADMIN_ID:
        await  message.answer("Здравствуйте! Выберите действие:", reply_markup=MAIN_KEYBOARD)
    else:
        await message.answer(
            "Привет! Отправь обращение в поддержку с темой и описанием (наш бот принимает только текст, если вы хотите отправить файл, вы сможете это сделать в личной беседе с поддержкой.")


@dp.message(Command("help"))
async def help(message: Message):
    logging.debug('help')
    if message.from_user.id == ADMIN_ID:
        await message.answer(
            """/get_appeal - Получить список обращений
/get_participant - Получить список новых участников для проверки
/get_decide_appeal - Получить список решённых обращений
/banned - Список заблокированных пользователей""")
    else:
        await message.answer('Отправьте сообщение, а после этого вам напишет наша поддержка в личном сообщении')


@dp.message(Command("banned"))
async def banned(message: Message):
    logging.info('banned')
    if message.from_user.id == ADMIN_ID:
        cursor.execute("SELECT * FROM users WHERE ban_status != 0")
        user_bans = fetchall_dict(many=True)

        if len(user_bans) == 0:
            await message.answer("Нет заблокированных пользователей")
        else:
            for user in user_bans:
                # Получаем статус из словаря
                if user['ban_status'] == 1:
                    status = 'На день'
                elif user['ban_status'] == 2:
                    status = 'На неделю'
                elif user['ban_status'] == 3:
                    status = 'Навсегда'
                else:
                    status = 'Неопределено'

                keyboard = InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="Разблокировать", callback_data=f"confirm_free_{user['id']}")]
                ])

                await message.answer(f"{user['username']}({user['user_id']}) - {status}\n", reply_markup=keyboard)
    else:
        logging.warning(f'{message.from_user.id} - ?banned')

@dp.message(Command("get_decide_appeal"))
@rate_limit(limit=15, show=True, too_often=1)
async def get_decide_appeal(message: Message, bot: Bot):
    if message.from_user.id != ADMIN_ID:
        logging.warning(f'{message.from_user.id} - ?get_decide_appeal')
        return
    cursor.execute(
        'SELECT requests.id AS req_id, users.id AS us_id, users.username, users.user_id, requests.text_message, requests.timestamp FROM requests JOIN users ON users.id = requests.id_users WHERE requests.is_decide = 1')
    decide_requests = fetchall_dict(many=True)

    if decide_requests != []:
        for request in decide_requests:
            req_id = request['req_id']
            username = request['username']
            text = request['text_message']
            user_id = request['user_id']
            timestamp = request['timestamp']

            user_link = f"https://t.me/{username}" if username else f"tg://user?id={user_id}"

            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="Перейти в чат с пользователем", url=user_link)]
            ])

            await bot.send_message(
                ADMIN_ID,
                f"✅📩 Решённое обращение №{req_id}\nот {username} \n({timestamp})\n\n🔹 Сообщение: {text}\n",
                reply_markup=keyboard
            )
    else:
        await bot.send_message(ADMIN_ID, "Решённых обращений не найдено.")


@dp.message(Command("get_appeal"))
@rate_limit(limit=10, show=True, too_often=3)
async def get_appeal(message: Message, bot: Bot):
    logging.info('get_appeal')
    if message.from_user.id != ADMIN_ID:
        logging.warning(f'{message.from_user.id} - ?get_appeal')
        return

    cursor.execute(
        'SELECT requests.id AS req_id, users.id AS us_id, users.username, users.user_id, requests.text_message, requests.timestamp FROM requests JOIN users ON users.id = requests.id_users WHERE requests.is_decide = 0')
    support_requests = fetchall_dict(many=True)

    if support_requests != []:
        for request in support_requests:
            us_id = request['us_id']
            req_id = request['req_id']
            username = request['username']
            text = request['text_message']
            user_id = request['user_id']
            timestamp = request['timestamp']

            user_link = f"https://t.me/{username}" if username else f"tg://user?id={user_id}"

            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ Решено", callback_data=f"confirm_resolve_{req_id}")],
                [InlineKeyboardButton(text="🚫 Спам", callback_data=f"confirm_ban_{us_id}")],
                [InlineKeyboardButton(text="Перейти в чат с пользователем", url=user_link)]
            ])

            await bot.send_message(
                ADMIN_ID,
                f"📩 Старое обращение №{req_id}\nот {username} \n({timestamp})\n\n🔹 Сообщение: {text}\n",
                reply_markup=keyboard
            )
    else:
        await bot.send_message(ADMIN_ID, "Обращений не найдено.")


@dp.message(Command("get_participant"))
@rate_limit(limit=15, show=True, too_often=2)
async def get_participant(message: Message, bot: Bot):
    logging.info('get_participant')
    if message.from_user.id != ADMIN_ID:
        logging.warning(f'{message.from_user.id} - ?get_participant')
        return
    try:
        conn = connect_to_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute('''
SELECT 
    p.*, 
    u.familia AS user_familia, 
    u.ima AS user_ima, 
    u.otchestvo AS user_otchestvo, 
    u.pochta AS user_pochta
FROM participant p
JOIN users u ON u.id = p.id_user_create
WHERE p.is_visible = FALSE;
''')

        participants = cursor.fetchall()
        if participants == []:
            await bot.send_message(ADMIN_ID, "Участников не найдено.")
            return

        loading_message = await message.answer(
            f"⏳ Загружаем участников ({len(participants)}), пожалуйста, подождите...")

        for participant in participants:

            cursor.execute('''
                        SELECT image_url 
                        FROM image_participant 
                        WHERE participant_id = %s;
                        ''', (participant['id'],))
            images_data = cursor.fetchall()

            cursor.execute('''
                        SELECT text_reward, image_url 
                        FROM reward 
                        WHERE users_id = %s;
                        ''', (participant['id'],))
            reward_data = cursor.fetchall()

            reward_text = []
            image_participant = []
            if not participant['main_image_url'] in (None, ''):
                file_path = os.path.join(SITE_PATH, participant['main_image_url'].replace('\\', '/'))
                if os.path.exists(file_path):
                    image_participant.append(
                        InputMediaPhoto(media=FSInputFile(file_path),
                                        caption='Главное изображение')
                    )
                else:
                    image_participant.append('нет фото 1')
                    logging.error(f'Ошибка загрузки {file_path}')

            for i in reward_data:
                if not i['text_reward'] in (None, ''):
                    reward_text.append(f"{i['text_reward']} {'-' if i['image_url'] in (None, '') else '+'}")

                if not i['image_url'] in (None, ''):
                    file_path = os.path.join(SITE_PATH, i['image_url'].replace('\\', '/'))
                    if os.path.exists(file_path):
                        image_participant.append(
                            InputMediaPhoto(media=FSInputFile(file_path),
                                            caption=i['text_reward'])
                        )
                    else:
                        image_participant.append('нет фото 2')
                        logging.error(f'Ошибка загрузки {file_path}')

            for i in images_data:
                if not i['image_url'] in (None, ''):
                    file_path = os.path.join(SITE_PATH, i['image_url'].replace('\\', '/'))
                    if os.path.exists(file_path):
                        image_participant.append(
                            InputMediaPhoto(media=FSInputFile(file_path),
                                            caption='Дополнительное изображение')
                        )
                    else:
                        image_participant.append('нет фото 3')
                        logging.error(f'Ошибка загрузки {file_path}')

            reward_text = '\n'.join(reward_text)

            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ Сделать видимым", callback_data=f"confirm_visible_{participant['id']}")],
                [InlineKeyboardButton(text="❌ Вынужден удалить", callback_data=f"confirm_delete_{participant['id']}")]
            ])
            text_participant = f"""🪖 Новый участник №{participant['id']}  
📅 Дата добавления: \n{participant['created_at']}  

🔷 ФИО: \n{participant['familia']} {participant['ima']} {participant['otchestvo']}  
🔷 Дата жизни: \n{participant['birth_date']} – {participant['dearth_date']}  
🔷 Место рождения: \n{participant['birth_place']}  
🔷 Место захоронения: \n{participant['military_burial']}  

🔷 Информация:
📚 Обучение: \n{participant['study']}  
🎖  Воинские части: \n{participant['military_units']}  
🔥 Боевые операции: \n{participant['combat_operations']}  
📜 История пользователя: \n{participant['user_history']}  

🏅 Награды: \n{reward_text}  

⭐️ Статус: {"Защитник" if participant['is_graduate'] else "Герой"}  
👁  Видимость профиля: {"Виден" if participant['is_visible'] else "Скрыт"}

👤 Добавил: \n{participant['user_familia']} {participant['user_ima']} {participant['user_otchestvo']}  
✉  Контакт: {participant['user_pochta']}  
"""
            if not (str(participant['id']) in visible_requests):
                visible_requests[str(participant['id'])] = {
                    "message_ids": []  # ID сообщений, которые надо удалить
                }
            save_visible_requests()

            if image_participant == []:
                msg = await bot.send_message(
                    ADMIN_ID,
                    text_participant,

                    reply_markup=keyboard
                )
                visible_requests[str(participant['id'])]['message_ids'].append(msg.message_id)
            else:
                try:
                    media_messages = await bot.send_media_group(chat_id=message.from_user.id, media=image_participant)
                    for media_message in media_messages:
                        visible_requests[str(participant['id'])]['message_ids'].append(media_message.message_id)
                except:
                    media_messages = await bot.send_message(chat_id=message.from_user.id,
                                                            text=f'не удалось загрузить фотографии ({len(image_participant)})')
                    visible_requests[str(participant['id'])]['message_ids'].append(media_messages.message_id)

                button_message = await bot.send_message(chat_id=message.from_user.id, text=text_participant,
                                                        reply_markup=keyboard)

                visible_requests[str(participant['id'])]['message_ids'].append(button_message.message_id)

        await bot.delete_message(chat_id=message.chat.id, message_id=loading_message.message_id)
    except Exception as e:
        # await call.answer("Произошла ошибка при загрузке данных", show_alert=True)
        logging.error(f"ошибка при загрузке данных {e}")
        return

    finally:
        if 'cursor' in locals() and cursor:
            cursor.close()
        if 'conn' in locals() and conn:
            conn.close()


@dp.callback_query(lambda call: call.data.startswith("confirm_visible_"))
async def confirm_visible(call: CallbackQuery):
    participant_id = call.data.split('_')[2]
    logging.debug(f'confirm_visible_{participant_id}')

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Да, сделать видимым", callback_data=f"visible_{participant_id}")],
        [InlineKeyboardButton(text="❌ Нет, оставить", callback_data=f"cancel_visible_{participant_id}")]
    ])
    await call.message.edit_reply_markup(reply_markup=keyboard)
    await call.answer()

@dp.callback_query(lambda call: call.data.startswith("confirm_delete_"))
async def confirm_delete(call: CallbackQuery):
    participant_id = call.data.split('_')[2]
    logging.debug(f'confirm_delete_{participant_id}')

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Да, удалить запись навсегда", callback_data=f"delete_{participant_id}")],
        [InlineKeyboardButton(text="❌ Нет, оставить", callback_data=f"cancel_visible_{participant_id}")]
    ])
    await call.message.edit_reply_markup(reply_markup=keyboard)
    await call.answer()

@dp.callback_query(lambda call: call.data.startswith("confirm_free_"))
async def confirm_free(call: CallbackQuery):
    us_id = call.data.split('_')[2]
    logging.debug(f'confirm_free_{us_id}')

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Да, разблокировать", callback_data=f"free_{us_id}")],
        [InlineKeyboardButton(text="❌ Нет, оставить", callback_data=f"cancel_free_{us_id}")]
    ])
    await call.message.edit_reply_markup(reply_markup=keyboard)
    await call.answer()


@dp.callback_query(lambda call: call.data.startswith("cancel_free_"))
async def cancel_free(call: CallbackQuery):
    us_id = call.data.split('_')[2]
    logging.debug(f'cancel_free_{us_id}')

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Разблокировать", callback_data=f"confirm_free_{us_id}")]
    ])
    await call.message.edit_reply_markup(reply_markup=keyboard)
    await call.answer()


@dp.callback_query(lambda call: call.data.startswith("free_"))
async def resolve_request(call: CallbackQuery):
    us_id = call.data.split('_')[1]
    logging.info(f'free_{us_id}')

    cursor.execute('select * from users where ban_status != 0 AND id = ?', (us_id,))
    user_bans = fetchall_dict(many=False)
    if user_bans:
        username = user_bans['username']
        cursor.execute('UPDATE users SET ban_status = 0, ban_time = 0 where id = ?', (us_id,))
        conn.commit()
        await call.message.delete()
        await bot.send_message(user_bans['user_id'],
                               "🌟 Добро пожаловать обратно! 🌟\nМы рады сообщить вам, что ваш аккаунт успешно разблокирован! 🎉")
        await call.answer(f"Пользователь {username} разблокирован.", show_alert=True)
    else:
        await call.answer("Ошибка разблокировки.", show_alert=True)


@dp.callback_query(lambda call: call.data.startswith("cancel_visible_"))
async def cancel_visible(call: CallbackQuery):
    participant_id = call.data.split('_')[2]
    logging.debug(f'cancel_visible_{participant_id}')

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Сделать видимым", callback_data=f"confirm_visible_{participant_id}")],
        [InlineKeyboardButton(text="❌ Вынужден удалить", callback_data=f"confirm_delete_{participant_id}")]
    ])
    await call.message.edit_reply_markup(reply_markup=keyboard)
    await call.answer()


@dp.callback_query(lambda call: call.data.startswith("visible_"))
async def visible(call: CallbackQuery):
    participant_id = call.data.split('_')[1]
    logging.info(f'visible_{participant_id}')

    try:
        conn = connect_to_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM participant WHERE id = %s", (participant_id,))
        if cursor.fetchone():
            cursor.execute("UPDATE participant SET is_visible = True WHERE id = %s", (participant_id,))
            conn.commit()

            # Удаление данных из файла
            if participant_id in visible_requests:
                for msg_id in visible_requests[participant_id]['message_ids']:
                    try:
                        await bot.delete_message(call.message.chat.id, msg_id)
                    except Exception as e:
                        logging.warning(f"Ошибка при удалении сообщения {msg_id}: {e}")

                del visible_requests[participant_id]
                save_visible_requests()
            else:
                await call.answer("Обновите список", show_alert=True)
                return

        else:
            await call.answer("Участник не найден", show_alert=True)
            return

    except Exception as e:
        await call.answer("Произошла ошибка при загрузке данных", show_alert=True)
        return

    finally:
        if 'cursor' in locals() and cursor:
            cursor.close()
        if 'conn' in locals() and conn:
            conn.close()

    await call.answer("Участник стал видимым", show_alert=True)

@dp.callback_query(lambda call: call.data.startswith("delete_"))
async def delete(call: CallbackQuery):
    participant_id = call.data.split('_')[1]
    logging.info(f'delete_{participant_id}')

    try:
        conn = connect_to_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM participant WHERE id = %s", (participant_id,))
        if cursor.fetchone():

            # Удаление директории
            reward_folder = os.path.join(SITE_PATH, f'участник/{participant_id}')
            if os.path.exists(reward_folder):
                shutil.rmtree(reward_folder)
            else:
                logging.error('Директория не найдена')

            cursor.execute("DELETE FROM participant WHERE id = %s", (participant_id,))
            conn.commit()

            # Удаление данных из файла
            if participant_id in visible_requests:
                for msg_id in visible_requests[participant_id]['message_ids']:
                    try:
                        await bot.delete_message(call.message.chat.id, msg_id)
                    except Exception as e:
                        logging.warning(f"Ошибка при удалении сообщения {msg_id}: {e}")

                del visible_requests[participant_id]
                save_visible_requests()
            else:
                await call.answer("Обновите список", show_alert=True)
        else:
            await call.answer("Участник не найден", show_alert=True)
            return

    except Exception as e:
        import traceback
        logging.error(f'Произошла ошибка при загрузке данных {traceback.format_exc()}')
        await call.answer("Произошла ошибка при загрузке данных", show_alert=True)
        return

    finally:
        if 'cursor' in locals() and cursor:
            cursor.close()
        if 'conn' in locals() and conn:
            conn.close()

    await call.answer("Участник удалён навсегда", show_alert=True)

@dp.message()
@rate_limit(limit=20, show=True, max_attempts=9, too_often=2)
async def handle_support_request(message: Message, bot: Bot):
    user_id = message.from_user.id
    logging.debug(f'handle_support_request {user_id}')

    if user_id == ADMIN_ID:
        return
    message_text = message.text
    if not message_text:
        await message.answer(
            '''К сожалению наш бот принимает только текстовые обращения.
Если вам нужно отправить файлы, вы сможете поделиться ими в личной беседе после ответа.''')
        return

    current_time = int(time.time())
    date = datetime.utcfromtimestamp(current_time)
    date.strftime('%Y-%m-%d %H:%M:%S')

    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    users = fetchall_dict(many=False)
    if not users:
        username = message.from_user.username or message.from_user.full_name
        cursor.execute("INSERT INTO users (user_id,username) VALUES (?,?)",
                       (user_id, username))
        users = {'id': cursor.lastrowid, 'user_id': user_id, 'username': username, 'user_spam_attempts': 0,
                 'ban_status': 0, 'ban_time': 0}
        conn.commit()

    cursor.execute('INSERT INTO requests (id_users, text_message) VALUES (?,?)', (users['id'], message_text))
    requests = {'id': cursor.lastrowid, 'id_users': users['id'], 'text_message': message_text, 'is_decide': 0,
                'timestamp': date}
    conn.commit()

    user_link = f"https://t.me/{users['username']}" if users['username'] else f"tg://user?id={users['user_id']}"

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Решено", callback_data=f"confirm_resolve_{requests['id']}")],
        [InlineKeyboardButton(text="🚫 Спам", callback_data=f"confirm_ban_{users['id']}")],
        [InlineKeyboardButton(text="Перейти в чат с пользователем", url=user_link)]
    ])

    await bot.send_message(
        ADMIN_ID,
        f"📩 Новое обращение №{requests['id']}\n от {users['username']} \n({requests['timestamp']})\n\n🔹 Сообщение: {requests['text_message']}\n",
        reply_markup=keyboard
    )
    logging.info(f"отправлено админу {requests['id']}")
    await message.answer(
        f"Ваше обращение (№{requests['id']}) отправлено в поддержку. Ожидайте ответа.\nВремя ожидания не более одного дня")
    logging.info(f"отправлено пользователю {requests['id']}")


@dp.callback_query(lambda call: call.data.startswith("confirm_resolve_"))
async def confirm_resolve(call: CallbackQuery):
    req_id = call.data.split('_')[2]
    logging.debug(f'confirm_resolve_{req_id}')

    cursor.execute("SELECT * FROM requests WHERE id = ?", (req_id,))
    support_requests = fetchall_dict(many=False)
    if not support_requests:
        await call.answer("Обращение не найдено.", show_alert=True)
        return

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Да, закрыть", callback_data=f"resolve_{req_id}")],
        [InlineKeyboardButton(text="❌ Нет, оставить", callback_data=f"cancel_resolve_{req_id}")]
    ])
    await call.message.edit_reply_markup(reply_markup=keyboard)
    await call.answer()


@dp.callback_query(lambda call: call.data.startswith("cancel_resolve_"))
async def cancel_resolve(call: CallbackQuery):
    req_id = call.data.split('_')[2]
    logging.debug(f'cancel_resolve_{req_id}')

    cursor.execute("SELECT * FROM requests JOIN users ON users.id = requests.id_users WHERE requests.id = ?", (req_id,))
    request = fetchall_dict(many=False)
    if not request:
        await call.answer("Обращение не найдено.", show_alert=True)
        return

    user_link = f"https://t.me/{request['username']}" if request['username'] else f"tg://user?id={request['user_id']}"

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Решено", callback_data=f"confirm_resolve_{req_id}")],
        [InlineKeyboardButton(text="🚫 Спам", callback_data=f"confirm_ban_{request['id_users']}")],
        [InlineKeyboardButton(text="Перейти в чат с пользователем", url=user_link)]
    ])
    await call.message.edit_reply_markup(reply_markup=keyboard)
    await call.answer()


@dp.callback_query(lambda call: call.data.startswith("resolve_"))
async def resolve_request(call: CallbackQuery):
    req_id = call.data.split('_')[1]
    logging.info(f'resolve_{req_id}')

    cursor.execute("SELECT requests.id as req_id, user_id FROM requests JOIN users ON users.id = requests.id_users WHERE requests.id = ?", (req_id,))
    request = fetchall_dict(many=False)

    if request:
        cursor.execute("UPDATE requests SET is_decide = 1 WHERE id = ?", (req_id,))
        await bot.send_message(request['user_id'], f"Ваше обращение (№{request['req_id']}) было решено. Спасибо!")
        await call.message.delete()
        await call.answer("Обращение удалено.")
    else:
        await call.answer("Ошибка удаления.", show_alert=True)


@dp.callback_query(lambda call: call.data.startswith("confirm_ban_"))
async def confirm_ban(call: CallbackQuery):
    us_id = call.data.split('_')[2]
    logging.debug(f'confirm_ban_{us_id}')

    cursor.execute("SELECT * FROM requests WHERE id_users = ?", (us_id,))
    support_requests = fetchall_dict(many=False)

    if not support_requests:
        await call.answer("Обращение не найдено.", show_alert=True)
        return

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Да, заблокировать", callback_data=f"ban_{us_id}")],
        [InlineKeyboardButton(text="Обратно", callback_data=f"cancel_resolve_{support_requests['id']}")]
    ])

    await call.message.edit_reply_markup(reply_markup=keyboard)
    await call.answer()


@dp.callback_query(lambda call: call.data.startswith("ban_"))
async def ban(call: CallbackQuery, bot: Bot):
    us_id = call.data.split('_')[1]
    logging.info(f'ban_{us_id}')

    cursor.execute("SELECT * FROM users WHERE id = ?", (us_id,))
    support_requests = fetchall_dict(many=False)

    if not (support_requests):
        await call.answer("Обращение не найдено.", show_alert=True)
        return

    user_id = support_requests['user_id']

    cursor.execute("UPDATE users SET ban_time = -1,ban_status = 3  WHERE id = ?", (us_id,))
    conn.commit()

    try:
        await bot.send_message(user_id, "🚫 Вы были заблокированы администратором.")
    except:
        pass

    cursor.execute("DELETE FROM requests WHERE id_users = ?", (us_id,))
    conn.commit()

    await call.message.delete()
    await call.answer(
        "Пользователь заблокирован. \nДля удаления всех сообщений от спамера очистите чат и выполните команду /get_appeal",
        show_alert=True)

# запуск бота
async def main():
    logging.info('Бот запущен')

    await bot.set_my_description("👋 Добро пожаловать! Нажмите /start, чтобы начать.")
    await bot.send_message(ADMIN_ID, "🔔 Телеграмм бот перезагружен", reply_markup=MAIN_KEYBOARD,
                           disable_notification=True)
    await dp.start_polling(bot)


MAX_RETRIES = 5  # Количество попыток перед остановкой
RETRY_DELAY = 15  # Задержка перед повторным запуском

# запуск проверки запуска бота
async def run_with_retry():
    retry_count = 0
    while retry_count < MAX_RETRIES:
        try:
            await main()
            retry_count = 0
        except Exception as err:
            retry_count += 1
            logging.critical(f'Ошибка запуска ({retry_count}/{MAX_RETRIES}): {err}')
            await asyncio.sleep(RETRY_DELAY)
    exit()

def start():
    try:
        asyncio.run(run_with_retry())
    except Exception as err:
        logging.critical(f'Ошибка запуска программы: {err}')


if __name__ == "__main__":
    start()
