# Быстрый старт VK Captcha Auto Solver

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

Отредактируйте `config.json` и укажите ваш API ключ от 2captcha:
```json
{
  "api_key": "ваш_реальный_api_ключ",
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

## Шаг 4: Настройка Chrome

1. Откройте **Chrome** на Android устройстве

2. Откройте страницу с VK капчей (например, авторизация VK)

3. На ПК откройте Chrome → `chrome://inspect/#devices`
   - Должно быть видно ваше устройство

## Шаг 5: Запуск

```bash
python main.py
```

Скрипт:
1. ✅ Проверит подключение к устройству
2. ✅ Проверит баланс 2captcha
3. ✅ Настроит CDP подключение
4. 🔄 Начнет мониторинг экрана

## Тестирование модулей (опционально)

### Тест ADB
```bash
python adb_controller.py
```

### Тест CDP
```bash
# Проброс порта
adb forward tcp:9222 localabstract:chrome_devtools_remote

# Запуск теста
python cdp_extractor.py
```

### Тест детектора капчи
```bash
python captcha_detector.py
```

### Тест 2captcha
```bash
python captcha_solver.py YOUR_API_KEY
```

## Частые проблемы

### ADB не видит устройство
```bash
adb kill-server
adb start-server
adb devices
```

### CDP не подключается
```bash
# Убедитесь что порт пробросан
adb forward tcp:9222 localabstract:chrome_devtools_remote

# Проверьте в браузере на ПК
# http://localhost:9222/json
```

### Tesseract не найден (Windows)
- Скачайте: https://github.com/UB-Mannheim/tesseract/wiki
- Установите
- Добавьте в PATH: `C:\Program Files\Tesseract-OCR`

## Готово! 🎉

Теперь скрипт будет автоматически обнаруживать и решать VK капчу.

---

**Полная документация:** README.md
