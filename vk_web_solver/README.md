# Web Automation Sample (Legacy)

Этот раздел оставлен как исторический эксперимент. Для портфолио используется
основной набор инструментов из корня репозитория.

Работает через **SeleniumBase** (браузер на ПК), **не через ADB**.

## Как это работает

1. Запускает браузер с прокси (SeleniumBase + undetected-chromedriver)
2. Открывает VK, жмёт «Войти», вводит логин → вызывает капчу
3. Находит iframe капчи, извлекает `session_token`
4. Отправляет `VkCaptchaTask` в 2captcha API с прокси и user-agent
5. Получает решение (токен)

## Требования

- Python 3.10+
- Google Chrome установлен
- Рабочий прокси (HTTP/SOCKS5)
- API ключ 2captcha

## Установка

```bash
cd vk_web_solver
pip install -r requirements.txt
```

## Настройка

Отредактируйте `config.json`:

```json
{
    "api_key": "ВАШ_КЛЮЧ_2CAPTCHA",
    "vk_login": "1053893238",
    "proxy": "login:password@ip:port",
    "proxy_type": "http"
}
```

### Параметры

| Параметр | Описание |
|----------|---------|
| `api_key` | API ключ от 2captcha |
| `vk_login` | Любой валидный VK ID (для вызова капчи) |
| `proxy` | Прокси в формате `login:pass@ip:port` или `ip:port` |
| `proxy_type` | Тип прокси: `http`, `https`, `socks5` |

## Запуск

```bash
# Из конфига
python vk_captcha_solver.py

# Через аргументы
python vk_captcha_solver.py --login 1053893238 --proxy user:pass@1.2.3.4:8080 --api-key YOUR_KEY

# Все аргументы
python vk_captcha_solver.py --help
```

## Важно

Используйте только в тестовых средах или при наличии явного разрешения.
Соблюдайте правила сервисов и требования безопасности.

1. **Прокси обязателен** — без него капча может не появиться
2. **User-Agent должен совпадать** — скрипт автоматически берёт UA из браузера и передаёт в API
3. **Прокси в API = прокси в браузере** — несоответствие = ошибка решения
4. Капча может не появиться с первого раза — перезапустите скрипт

## Структура

```
vk_web_solver/
├── vk_captcha_solver.py   # Основной скрипт
├── config.json            # Конфигурация
├── requirements.txt       # Зависимости
└── README.md              # Документация
```

## Этапы работы скрипта

### Этап 1: Запуск браузера
SeleniumBase с `uc=True` (undetected-chromedriver) + прокси.

### Этап 2: Навигация
Открываем VK → «Войти» → выбираем логин → вводим ID → кнопка «Продолжить».

### Этап 3: Извлечение токена
Ищем `<iframe>` → переключаемся внутрь → `window.init.data.session_token`.

### Этап 4: Запрос к 2captcha
```json
{
    "clientKey": "API_KEY",
    "task": {
        "type": "VkCaptchaTask",
        "redirectUri": "https://id.vk.com/not_robot_captcha?session_token=...",
        "userAgent": "Mozilla/5.0 ...",
        "proxyType": "http",
        "proxyAddress": "1.2.3.4",
        "proxyPort": "8080"
    }
}
```

### Этап 5: Получение решения
Опрос `getTaskResult` каждые 5 секунд. Ответ содержит `solution.token`.

## Отличие от ADB-версии

| | ADB (main.py) | Web (vk_captcha_solver.py) |
|---|---|---|
| Платформа | Android устройство | ПК (Chrome) |
| Управление | ADB команды | Selenium |
| CDP | Через adb forward | Встроен |
| Прокси | На устройстве | В браузере |
| Применение | Мониторинг экрана | Прямой вход VK |
