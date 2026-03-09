# Быстрый старт Android Automation Toolkit

## Шаг 1: Установка зависимостей

### Windows PowerShell
```powershell
# Создать виртуальное окружение (опционально)
python -m venv venv
.\venv\Scripts\Activate.ps1

# Установить зависимости
pip install -r requirements.txt
```

### Linux/Mac
```bash
# Создать виртуальное окружение (опционально)
python3 -m venv venv
source venv/bin/activate

# Установить зависимости
pip install -r requirements.txt
```

## Шаг 2: Настройка конфигурации

```bash
# Создать config.json
cp config.example.json config.json
```

Отредактируйте `config.json` и укажите свои локальные параметры (ключи и токены не коммитьте):
```json
{
   "api_key": "YOUR_2CAPTCHA_API_KEY",
   "adb_device": "",
   "cdp_port": 9222,
   "check_interval": 1,
   "debug": true
}
```

## Шаг 3: Подключение Android устройства

1. Включите **USB-отладку** на Android:
   - Настройки → О телефоне → 7x нажать "Номер сборки"
   - Настройки → Для разработчиков → USB-отладка ✓

2. Подключите телефон через USB

3. Проверьте подключение:
   ```bash
   adb devices
   ```
   Должно показать ваше устройство.

## Шаг 4: Базовая проверка ADB

```bash
adb devices
python adb_controller.py
```

## Тестирование модулей (опционально)

### Тест ADB
```bash
python adb_controller.py
```

### Тест Frida
Следуйте инструкциям в README_FRIDA_SETUP.md.

## Частые проблемы

### ADB не видит устройство
```bash
adb kill-server
adb start-server
adb devices
```

### Tesseract не найден (Windows)
- Скачайте: https://github.com/UB-Mannheim/tesseract/wiki
- Установите
- Добавьте в PATH: `C:\Program Files\Tesseract-OCR`

## Готово! 🎉

Далее можно адаптировать сценарии под собственные задачи автоматизации.

---

**Полная документация:** README.md
