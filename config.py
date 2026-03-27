import os

# VK токен сообщества (берем из переменных окружения)
VK_TOKEN = os.environ.get("VK_TOKEN")

# Твой VK ID (тоже из переменных)
ADMIN_ID = int(os.environ.get("ADMIN_ID", 0))

# Токен Яндекс.Диска
YANDEX_TOKEN = os.environ.get("YANDEX_TOKEN")

# Пути к папкам на Яндекс.Диске
YANDEX_PATHS = {
    "zieng2": "/основная_впн_конфиги/zieng2/актуальные",
    "igareck": "/основная_впн_конфиги/igareck/актуальные"
}

# Рекомендуемый файл
RECOMMENDED_FILE = "vless_lite.txt"
RECOMMENDED_AUTHOR = "zieng2"

# Проверка, что все токены загружены
if not VK_TOKEN:
    raise Exception("VK_TOKEN не задан!")
if not YANDEX_TOKEN:
    raise Exception("YANDEX_TOKEN не задан!")
if not ADMIN_ID:
    raise Exception("ADMIN_ID не задан!")
