import json
import os
import yadisk
from vkbottle import Bot, Message
from vkbottle.bot import BotLabeler
from vkbottle import Keyboard, KeyboardButtonColor, Text, Callback
import config

# Инициализация бота
bot = Bot(token=config.VK_TOKEN)
labeler = BotLabeler()

# Инициализация Яндекс.Диска
y = yadisk.YaDisk(token=config.YANDEX_TOKEN)

# ==================== РАБОТА С ПОЛЬЗОВАТЕЛЯМИ ====================

def load_users():
    """Загружает список пользователей из JSON"""
    if not os.path.exists("users.json"):
        return {"allowed": [], "pending": [], "blocked": []}
    with open("users.json", "r", encoding="utf-8") as f:
        return json.load(f)

def save_users(users):
    """Сохраняет пользователей в JSON"""
    with open("users.json", "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=2)

def is_allowed(user_id):
    """Проверяет, есть ли пользователь в списке разрешенных"""
    users = load_users()
    return user_id in users["allowed"]

def is_admin(user_id):
    """Проверяет, является ли пользователь админом"""
    return user_id == config.ADMIN_ID

# ==================== КЛАВИАТУРЫ ====================

def get_main_keyboard():
    """Главная клавиатура"""
    keyboard = Keyboard(inline=False)
    keyboard.add(Text("📁 zieng2", payload={"action": "author", "author": "zieng2"}), color=KeyboardButtonColor.PRIMARY)
    keyboard.row()
    keyboard.add(Text("📁 igareck", payload={"action": "author", "author": "igareck"}), color=KeyboardButtonColor.PRIMARY)
    keyboard.row()
    keyboard.add(Text("⭐ Рекомендуемая ссылка", payload={"action": "recommended"}), color=KeyboardButtonColor.POSITIVE)
    keyboard.row()
    keyboard.add(Text("📋 Подать заявку", payload={"action": "request"}), color=KeyboardButtonColor.SECONDARY)
    return keyboard

def get_admin_keyboard():
    """Админ-клавиатура (только для админа)"""
    keyboard = Keyboard(inline=False)
    keyboard.add(Text("👥 Заявки", payload={"action": "admin_requests"}), color=KeyboardButtonColor.PRIMARY)
    keyboard.row()
    keyboard.add(Text("📋 Список пользователей", payload={"action": "admin_users"}), color=KeyboardButtonColor.SECONDARY)
    keyboard.row()
    keyboard.add(Text("🚫 Черный список", payload={"action": "admin_blocked"}), color=KeyboardButtonColor.NEGATIVE)
    keyboard.row()
    keyboard.add(Text("🔙 Назад", payload={"action": "back"}), color=KeyboardButtonColor.SECONDARY)
    return keyboard

def get_files_keyboard(author, files):
    """Клавиатура со списком файлов"""
    keyboard = Keyboard(inline=True)
    for i, filename in enumerate(files):
        keyboard.add(Callback(filename, payload={"action": "file", "author": author, "file": filename}))
        if (i + 1) % 2 == 0:
            keyboard.row()
    if len(files) % 2 != 0:
        keyboard.row()
    keyboard.add(Callback("🔙 Назад", payload={"action": "back"}), color=KeyboardButtonColor.SECONDARY)
    return keyboard

# ==================== ФУНКЦИИ ЯНДЕКС.ДИСКА ====================

def get_txt_files_from_folder(path):
    """Получает список .txt файлов из папки на Яндекс.Диске"""
    try:
        if not y.exists(path):
            return []
        files = []
        for item in y.listdir(path):
            if item.type == "file" and item.name.endswith(".txt"):
                files.append(item.name)
        return sorted(files)
    except Exception as e:
        print(f"Ошибка получения файлов: {e}")
        return []

def get_direct_link(remote_path):
    """Получает прямую ссылку на файл на Яндекс.Диске"""
    try:
        if not y.get_meta(remote_path).public_key:
            y.publish(remote_path)
        
        public_url = y.get_meta(remote_path).public_url
        
        if "?" in public_url:
            public_url += "&download=1"
        else:
            public_url += "?download=1"
        
        return public_url
    except Exception as e:
        print(f"Ошибка получения ссылки: {e}")
        return None

# ==================== ОБРАБОТЧИКИ СООБЩЕНИЙ ====================

@labeler.message(payload={"action": "start"})
async def start_handler(message: Message):
    """Обработчик команды /start"""
    user_id = message.from_id
    
    if not is_allowed(user_id):
        await message.answer(
            "🔒 Доступ ограничен. Для использования бота нужно подать заявку.\n\n"
            "Нажмите кнопку '📋 Подать заявку' для отправки запроса администратору.",
            keyboard=get_main_keyboard()
        )
        return
    
    await message.answer(
        "👋 Добро пожаловать! Выберите автора конфигов или получите рекомендуемую ссылку:",
        keyboard=get_main_keyboard()
    )

@labeler.message(text="Начать")
@labeler.message(payload={"action": "back"})
async def back_to_menu(message: Message):
    """Возврат в главное меню"""
    user_id = message.from_id
    
    if not is_allowed(user_id):
        await start_handler(message)
        return
    
    if is_admin(user_id):
        await message.answer(
            "👑 Админ-панель:",
            keyboard=get_admin_keyboard()
        )
    else:
        await message.answer(
            "👋 Главное меню:",
            keyboard=get_main_keyboard()
        )

@labeler.message(payload={"action": "author"})
async def show_author_files(message: Message):
    """Показывает файлы выбранного автора"""
    user_id = message.from_id
    author = message.get_payload_json().get("author")
    
    if not is_allowed(user_id):
        await message.answer("🔒 Доступ запрещен. Подайте заявку.")
        return
    
    path = config.YANDEX_PATHS.get(author)
    if not path:
        await message.answer("❌ Автор не найден.")
        return
    
    files = get_txt_files_from_folder(path)
    if not files:
        await message.answer(f"📁 В папке {author} нет доступных файлов.")
        return
    
    await message.answer(
        f"📁 Файлы автора {author}:\nВыберите нужный конфиг:",
        keyboard=get_files_keyboard(author, files)
    )

@labeler.callback(payload={"action": "file"})
async def send_file_link(message: Message):
    """Отправляет прямую ссылку на выбранный файл"""
    user_id = message.from_id
    payload = message.get_payload_json()
    author = payload.get("author")
    filename = payload.get("file")
    
    if not is_allowed(user_id):
        await message.answer("🔒 Доступ запрещен.")
        return
    
    path = f"{config.YANDEX_PATHS.get(author)}/{filename}"
    direct_link = get_direct_link(path)
    
    if direct_link:
        await message.answer(
            f"✅ Прямая ссылка на {filename}:\n\n{direct_link}\n\n"
            f"📌 Скопируйте ссылку и вставьте в приложение."
        )
    else:
        await message.answer("❌ Не удалось получить ссылку. Попробуйте позже.")

@labeler.message(payload={"action": "recommended"})
async def send_recommended_link(message: Message):
    """Отправляет рекомендуемую ссылку"""
    user_id = message.from_id
    
    if not is_allowed(user_id):
        await message.answer("🔒 Доступ запрещен.")
        return
    
    path = f"{config.YANDEX_PATHS.get(config.RECOMMENDED_AUTHOR)}/{config.RECOMMENDED_FILE}"
    direct_link = get_direct_link(path)
    
    if direct_link:
        await message.answer(
            f"⭐ Рекомендуемая ссылка (vless_lite от zieng2):\n\n{direct_link}\n\n"
            f"📌 Это наиболее стабильный конфиг для большинства пользователей."
        )
    else:
        await message.answer("❌ Не удалось получить рекомендуемую ссылку.")

@labeler.message(payload={"action": "request"})
async def send_request(message: Message):
    """Подача заявки на доступ"""
    user_id = message.from_id
    
    users = load_users()
    
    if user_id in users["allowed"]:
        await message.answer("✅ Вы уже имеете доступ к боту.")
        return
    
    if user_id in users["pending"]:
        await message.answer("⏳ Ваша заявка уже отправлена. Ожидайте одобрения администратором.")
        return
    
    if user_id in users["blocked"]:
        await message.answer("🚫 Вы заблокированы. Обратитесь к администратору.")
        return
    
    users["pending"].append(user_id)
    save_users(users)
    
    await message.answer(
        "📨 Заявка отправлена администратору. После одобрения вы получите уведомление."
    )
    
    await bot.api.messages.send(
        peer_id=config.ADMIN_ID,
        message=f"🆕 Новая заявка на доступ!\n\nПользователь: [id{user_id}|]"
    )

# ==================== АДМИН-ФУНКЦИИ ====================

@labeler.message(payload={"action": "admin_requests"})
async def show_requests(message: Message):
    """Показывает список заявок (только админ)"""
    if not is_admin(message.from_id):
        return
    
    users = load_users()
    pending = users.get("pending", [])
    
    if not pending:
        await message.answer("📭 Нет активных заявок.")
        return
    
    keyboard = Keyboard(inline=True)
    for user_id in pending:
        keyboard.add(Callback(
            f"✅ Одобрить [id{user_id}|]",
            payload={"action": "approve", "user_id": user_id}
        ), color=KeyboardButtonColor.POSITIVE)
        keyboard.add(Callback(
            f"❌ Отклонить [id{user_id}|]",
            payload={"action": "reject", "user_id": user_id}
        ), color=KeyboardButtonColor.NEGATIVE)
        keyboard.row()
    
    await message.answer(f"📋 Активные заявки ({len(pending)}):", keyboard=keyboard)

@labeler.callback(payload={"action": "approve"})
async def approve_user(message: Message):
    """Одобряет пользователя"""
    if not is_admin(message.from_id):
        return
    
    payload = message.get_payload_json()
    user_id = payload.get("user_id")
    
    users = load_users()
    
    if user_id in users["pending"]:
        users["pending"].remove(user_id)
        users["allowed"].append(user_id)
        save_users(users)
        
        await bot.api.messages.send(
            peer_id=user_id,
            message="✅ Ваша заявка одобрена! Теперь вы можете пользоваться ботом.\n\nНапишите 'Начать' для старта."
        )
        
        await message.answer(f"✅ Пользователь [id{user_id}|] одобрен.")
    else:
        await message.answer("❌ Пользователь не найден в списке заявок.")

@labeler.callback(payload={"action": "reject"})
async def reject_user(message: Message):
    """Отклоняет пользователя"""
    if not is_admin(message.from_id):
        return
    
    payload = message.get_payload_json()
    user_id = payload.get("user_id")
    
    users = load_users()
    
    if user_id in users["pending"]:
        users["pending"].remove(user_id)
        save_users(users)
        
        await bot.api.messages.send(
            peer_id=user_id,
            message="❌ Ваша заявка отклонена администратором."
        )
        
        await message.answer(f"❌ Пользователь [id{user_id}|] отклонен.")

@labeler.message(payload={"action": "admin_users"})
async def show_users(message: Message):
    """Показывает список разрешенных пользователей"""
    if not is_admin(message.from_id):
        return
    
    users = load_users()
    allowed = users.get("allowed", [])
    
    if not allowed:
        await message.answer("📭 Нет разрешенных пользователей.")
        return
    
    user_list = []
    for user_id in allowed:
        user_list.append(f"[id{user_id}|]")
    
    await message.answer(
        f"👥 Разрешенные пользователи ({len(allowed)}):\n\n" + "\n".join(user_list)
    )

@labeler.message(payload={"action": "admin_blocked"})
async def show_blocked(message: Message):
    """Показывает черный список"""
    if not is_admin(message.from_id):
        return
    
    users = load_users()
    blocked = users.get("blocked", [])
    
    if not blocked:
        await message.answer("🚫 Черный список пуст.")
        return
    
    keyboard = Keyboard(inline=True)
    for user_id in blocked:
        keyboard.add(Callback(
            f"🔓 Разблокировать [id{user_id}|]",
            payload={"action": "unblock", "user_id": user_id}
        ), color=KeyboardButtonColor.SECONDARY)
        keyboard.row()
    
    await message.answer(f"🚫 Черный список ({len(blocked)}):", keyboard=keyboard)

@labeler.callback(payload={"action": "unblock"})
async def unblock_user(message: Message):
    """Разблокирует пользователя"""
    if not is_admin(message.from_id):
        return
    
    payload = message.get_payload_json()
    user_id = payload.get("user_id")
    
    users = load_users()
    
    if user_id in users["blocked"]:
        users["blocked"].remove(user_id)
        users["allowed"].append(user_id)
        save_users(users)
        
        await message.answer(f"✅ Пользователь [id{user_id}|] разблокирован.")
    else:
        await message.answer("❌ Пользователь не найден в черном списке.")

# ==================== ЗАПУСК БОТА ====================

@bot.on.private_message(text="Начать")
async def start_private(message: Message):
    await start_handler(message)

@bot.on.private_message(text="/start")
async def start_slash(message: Message):
    await start_handler(message)

if __name__ == "__main__":
    print("🤖 Бот запущен!")
    bot.run()
