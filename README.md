# Node Monitor Bot

Простой мониторинг доступности хостов: раз в N секунд бот пингует список нод по TCP и пишет в Telegram, когда какая-то из них падает или снова поднимается.

Никаких сторонних библиотек для Telegram — сообщения уходят напрямую через Bot API, зависимости минимальные.

## Что умеет

- Проверяет TCP-порт каждого хоста с заданным интервалом.
- Шлёт алерт не сразу, а после N неудачных проверок подряд (`fail_threshold`) — чтобы не спамить на каждый одиночный таймаут.
- Отдельно уведомляет, когда нода вернулась в строй.
- Список нод и все настройки — в обычном JSON.

## Запуск

```bash
pip install -r requirements.txt

cp .env.example .env                 # TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID
cp config.example.json config.json   # ноды, интервал, порог

python bot.py
```

## Настройка

`.env` — токен бота и chat id.

`config.json` — `check_interval` (сек), `fail_threshold`, `check_port` и список `nodes` вида `{name, host, port}`. Этот файл в `.gitignore`, потому что содержит реальные адреса; в репозиторий коммитится только `config.example.json`.

## Лицензия

MIT.
