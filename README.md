# VK Captcha Auto Solver

Автоматическое решение VK капчи (слайдер-пазл) на Android устройствах через ADB и Chrome DevTools Protocol.

## 🎯 Возможности

- ✅ Автоматическое обнаружение VK капчи на экране Android
- ✅ Извлечение `session_token` через Chrome DevTools Protocol
- ✅ Решение капчи через 2captcha API
- ✅ Автоматическая эмуляция свайпа слайдера
- ✅ Поддержка реальных устройств и эмуляторов
- ✅ Детектор капчи по OCR и цветовым признакам

## 📦 Требования

### Системные требования
- **Python 3.10+**
- **ADB (Android Debug Bridge)** — входит в Android SDK Platform Tools
- **Tesseract OCR** — для распознавания текста

### Android устройство
- USB-отладка включена
- Chrome/Chromium-based браузер с включенным remote debugging
- Android 7.0+ рекомендуется

## 🔧 Установка

### 1. Установка зависимостей Python

```bash
pip install -r requirements.txt
```

### 2. Установка ADB

**Windows:**
1. Скачайте [Android SDK Platform Tools](https://developer.android.com/studio/releases/platform-tools)
2. Распакуйте и добавьте путь в PATH

**Linux/Mac:**
```bash
# Ubuntu/Debian
sudo apt install android-tools-adb

# Mac (Homebrew)
brew install android-platform-tools
```

Проверка:
```bash
adb version
```

### 3. Установка Tesseract OCR

**Windows:**
1. Скачайте установщик: https://github.com/UB-Mannheim/tesseract/wiki
2. Установите и добавьте в PATH
3. Скачайте языковые пакеты: русский и английский

**Linux:**
```bash
sudo apt install tesseract-ocr tesseract-ocr-rus tesseract-ocr-eng
```

**Mac:**
```bash
brew install tesseract tesseract-lang
```

### 4. Получение API ключа 2captcha

1. Зарегистрируйтесь на [2captcha.com](https://2captcha.com)
2. Пополните баланс (минимум $1-3)
3. Скопируйте API ключ из личного кабинета

### 5. Настройка проекта

```bash
# Скопируйте пример конфигурации
cp config.example.json config.json

# Отредактируйте config.json и укажите ваш API ключ
```

**config.json:**
```json
{
  "api_key": "ВАШ_API_КЛЮЧ_ОТ_2CAPTCHA",
  "adb_device": "",
  "cdp_port": 9222,
  "check_interval": 1,
  "debug": true
}
```

## 🚀 Использование

### Подготовка Android устройства

1. **Включите USB-отладку:**
   - Настройки → О телефоне → 7 раз нажмите на "Номер сборки"
   - Настройки → Для разработчиков → USB-отладка (включить)

2. **Включите remote debugging в Chrome:**
   - Откройте Chrome на Android
   - Перейдите на `chrome://inspect`
   - Откройте Chrome на ПК → `chrome://inspect/#devices`
   - Убедитесь что устройство видно

3. **Подключите устройство через USB:**
   ```bash
   adb devices
   # Должно показать: список устройств
   ```

### Запуск скрипта

```bash
python main.py
```

### Процесс работы

1. Скрипт проверяет подключение к устройству
2. Проверяет баланс 2captcha
3. Настраивает CDP подключение
4. Начинает мониторинг экрана каждую секунду
5. При обнаружении капчи:
   - Извлекает `session_token`
   - Отправляет в 2captcha
   - Получает решение (координаты свайпа)
   - Эмулирует свайп слайдера
   - Ждет 5 секунд и продолжает мониторинг

### Тестирование модулей

**ADB Controller:**
```bash
python adb_controller.py
```

**CDP Extractor:**
```bash
# Сначала пробросьте порт
adb forward tcp:9222 localabstract:chrome_devtools_remote

python cdp_extractor.py
```

**Captcha Solver:**
```bash
python captcha_solver.py YOUR_API_KEY
```

**Captcha Detector:**
```bash
python captcha_detector.py
```

## 📁 Структура проекта

```
├── main.py                  # Главный скрипт
├── adb_controller.py        # Управление Android через ADB
├── cdp_extractor.py         # Извлечение session_token через CDP
├── captcha_solver.py        # Интеграция с 2captcha API
├── captcha_detector.py      # Детектор капчи и управление слайдером
├── requirements.txt         # Python зависимости
├── config.json             # Конфигурация (создается вручную)
├── config.example.json     # Пример конфигурации
├── PLAN.md                 # Техническая документация
└── README.md              # Это файл
```

## ⚙️ Конфигурация

### Параметры config.json

| Параметр | Описание | По умолчанию |
|----------|----------|--------------|
| `api_key` | API ключ 2captcha | - (обязательно) |
| `adb_device` | ID устройства ADB (если несколько) | "" (первое) |
| `cdp_port` | Порт CDP | 9222 |
| `check_interval` | Интервал проверки капчи (сек) | 1 |
| `debug` | Режим отладки (скриншоты, логи) | false |

## 🐛 Решение проблем

### ADB не видит устройство
- Проверьте USB кабель (должен поддерживать передачу данных)
- Разрешите отладку на устройстве (появится диалог)
- Попробуйте: `adb kill-server && adb start-server`

### CDP не подключается
- Убедитесь что Chrome открыт на Android
- Проверьте проброс порта: `adb forward tcp:9222 localabstract:chrome_devtools_remote`
- Откройте на ПК: `http://localhost:9222/json` (должен показать список вкладок)

### session_token не извлекается
- Откройте страницу с капчей в Chrome на Android
- Проверьте что капча загружена полностью
- Включите debug режим для просмотра HTML: `get_page_html()`

### Tesseract не найден
- Windows: убедитесь что Tesseract добавлен в PATH
- Или укажите путь в коде:
  ```python
  pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
  ```

### Слайдер не двигается
- Координаты могут не совпадать
- Включите debug режим и проверьте XML dump
- Попробуйте вручную задать координаты слайдера

## 📊 Производительность

- **Обнаружение капчи:** < 1 сек
- **Извлечение токена:** 1-2 сек
- **Решение через 2captcha:** 10-30 сек (зависит от нагрузки сервиса)
- **Эмуляция свайпа:** < 1 сек

**Стоимость:** ~$0.003-0.01 за одну капчу

## ⚠️ Ограничения

- Работает только с VK капчей (слайдер-пазл)
- Требует Chrome на Android (или Chromium-based браузер)
- session_token должен быть доступен через JavaScript
- Координаты слайдера могут меняться в зависимости от разрешения экрана

## 🔒 Безопасность

- API ключ хранится в `config.json` (не коммитьте его!)
- Добавьте `config.json` в `.gitignore`
- Используйте прокси если требуется (VkCaptchaTask вместо VkCaptchaTaskProxyless)

## 📝 TODO

- [ ] Поддержка других типов VK капчи
- [ ] Автоматическая калибровка координат слайдера
- [ ] Web интерфейс для мониторинга
- [ ] Поддержка iOS устройств
- [ ] Docker контейнер для развертывания

## 📄 Лицензия

MIT License - свободно используйте в своих проектах.

## 🤝 Вклад

Pull requests приветствуются! Для крупных изменений, сначала откройте issue для обсуждения.

## 📞 Поддержка

- GitHub Issues: для багов и предложений
- 2captcha Support: для вопросов по API

---

**Создано для образовательных целей. Используйте ответственно.**
