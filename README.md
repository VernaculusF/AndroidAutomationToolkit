# Android Automation Toolkit (Portfolio Edition)

Набор инструментов для автоматизации Android-устройств и инструментирования WebView-потоков.
Проект демонстрирует работу с ADB, Frida, конфигами, таймаутами, логированием и отказоустойчивостью.

## Что здесь показано

- Управление устройством через ADB (скриншоты, тап/свайп, UI-дампы).
- Инструментирование WebView через Frida и перехват JS-событий.
- Шаблон интеграции с внешним API для асинхронных задач.
- Единый конфиг, безопасные дефолты, .gitignore для секретов.

## Быстрый старт (безопасный)

1) Установить зависимости:
```bash
pip install -r requirements.txt
```

2) Создать конфиг:
```bash
cp config.example.json config.json
```

3) Проверить ADB:
```bash
adb devices
python adb_controller.py
```

## Структура

```
├── adb_controller.py        # ADB утилиты: скриншот, tap/swipe, UI dump
├── frida_hook.js            # Пример WebView hooks (JS)
├── frida_captcha_solver.py  # Пример Frida-клиента с внешним API
├── captcha_solver.py        # Пример асинхронного API клиента
├── test_captcha.py          # Демонстрационный сценарий (можно адаптировать)
├── config.example.json      # Шаблон конфигурации
├── QUICKSTART.md            # Быстрый запуск
└── README_FRIDA_SETUP.md    # Frida настройка и запуск
```

## Безопасность и публикация

- Реальные ключи, токены и прокси не хранятся в репозитории.
- Локальные конфиги игнорируются через .gitignore.
- При случайной утечке ключей их нужно отозвать и заменить.

## Лицензия

MIT
