import asyncio
import json
import logging
import os
import socket
from datetime import datetime
from urllib.request import Request, urlopen
from urllib.parse import quote

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")


def load_config() -> dict:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def send_telegram(text: str) -> None:
    """Отправка сообщения в Telegram через Bot API (без сторонних библиотек)."""
    url = (
        f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"
        f"/sendMessage?chat_id={TELEGRAM_CHAT_ID}"
        f"&text={quote(text)}&parse_mode=HTML"
    )
    try:
        req = Request(url, method="GET")
        urlopen(req, timeout=10)
        log.info("Telegram-сообщение отправлено")
    except Exception as e:
        log.error("Ошибка отправки в Telegram: %s", e)


def check_node(host: str, port: int, timeout: float = 5.0) -> bool:
    """Проверка доступности ноды через TCP-соединение."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except (socket.timeout, ConnectionRefusedError, OSError):
        return False


async def monitor(config: dict) -> None:
    interval = config.get("check_interval", 30)
    threshold = config.get("fail_threshold", 3)
    nodes = config["nodes"]

    # Счётчик последовательных неудач для каждой ноды
    fail_counts: dict[str, int] = {n["host"]: 0 for n in nodes}
    # Текущий статус: True = жива, False = упала (уведомление уже отправлено)
    node_alive: dict[str, bool] = {n["host"]: True for n in nodes}

    log.info(
        "Мониторинг запущен: %d нод, интервал %d сек, порог %d",
        len(nodes), interval, threshold,
    )

    while True:
        for node in nodes:
            host = node["host"]
            port = node.get("port", config.get("check_port", 22))
            name = node["name"]

            alive = await asyncio.to_thread(check_node, host, port)

            if alive:
                if not node_alive[host]:
                    # Нода восстановилась
                    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    msg = (
                        f"✅ <b>{name}</b> снова доступен\n"
                        f"🖥 Хост: <code>{host}:{port}</code>\n"
                        f"🕐 Время: {now}"
                    )
                    send_telegram(msg)
                    log.info("Нода восстановилась: %s (%s)", name, host)
                    node_alive[host] = True
                fail_counts[host] = 0
            else:
                fail_counts[host] += 1
                log.warning(
                    "Нода %s (%s) не отвечает (%d/%d)",
                    name, host, fail_counts[host], threshold,
                )

                if fail_counts[host] >= threshold and node_alive[host]:
                    # Порог превышен — отправляем уведомление
                    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    msg = (
                        f"🔴 <b>{name}</b> не отвечает!\n"
                        f"🖥 Хост: <code>{host}:{port}</code>\n"
                        f"⚠️ Не отвечает {threshold} проверок подряд\n"
                        f"🕐 Время: {now}"
                    )
                    send_telegram(msg)
                    log.error("АЛЕРТ: нода упала — %s (%s)", name, host)
                    node_alive[host] = False

        await asyncio.sleep(interval)


def main() -> None:
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        log.error("Задайте TELEGRAM_BOT_TOKEN и TELEGRAM_CHAT_ID в .env")
        return

    config = load_config()
    log.info("Конфиг загружен: %s", CONFIG_PATH)

    asyncio.run(monitor(config))


if __name__ == "__main__":
    main()
