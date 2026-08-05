# Android Automation Toolkit

Набор Python- и JavaScript-инструментов для управления Android через ADB и инструментирования приложений через Frida. В репозитории также находятся клиенты для передачи CAPTCHA во внешний сервис распознавания.

## Возможности

- `adb_controller.py` выполняет снимки экрана, нажатия, жесты и выгрузку дерева интерфейса через ADB.
- `frida_hook.js` перехватывает события и данные WebView в процессе Android-приложения.
- `frida_captcha_solver.py` загружает Frida-хук и связывает полученные данные с внешним API распознавания.
- `captcha_solver.py` создаёт задачи 2Captcha и опрашивает API до получения результата.
- `test_captcha.py` содержит демонстрационный сценарий обработки CAPTCHA.
- `vk_web_solver/` содержит отдельный экспериментальный Web-решатель.

## Стек

- Python 3
- JavaScript
- Android Debug Bridge
- Frida
- Requests
- OpenCV, Pillow и Tesseract

## Быстрый старт

Установите Android SDK Platform Tools, Python и зависимости:

```bash
git clone https://github.com/VernaculusF/AndroidAutomationToolkit.git
cd AndroidAutomationToolkit
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp config.example.json config.json
adb devices
python adb_controller.py
```

Для сценариев Frida установите соответствующие Python-зависимости и совместимый `frida-server` на тестовое устройство. Дополнительные команды приведены в `README_FRIDA_SETUP.md` и `QUICKSTART.md`. Не добавляйте ключи API, прокси и локальный `config.json` в Git.

## Структура проекта

```text
adb_controller.py         управление устройством через ADB
captcha_solver.py         клиент внешнего API распознавания
frida_captcha_solver.py   Frida-клиент и обработка событий
frida_hook.js             JavaScript-хуки для WebView
test_captcha.py           демонстрационный сценарий
config.example.json       пример конфигурации
vk_web_solver/            экспериментальный Web-решатель
QUICKSTART.md             дополнительные команды запуска
README_FRIDA_SETUP.md     настройка Frida
```

Инструменты следует запускать только на устройствах и приложениях, для тестирования которых у пользователя есть разрешение. Доступность сценариев зависит от версии Android, приложения, Frida и внешнего API.

## Лицензия

MIT
