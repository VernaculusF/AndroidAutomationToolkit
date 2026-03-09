# Frida WebView Instrumentation

## Быстрый старт

Этот раздел описывает базовую настройку Frida для перехвата событий WebView и
логирования JS-вызовов в Android-приложении.

---

## ✅ Требования

- **Android device** версия 10+ (рутованный)
- **Python 3.8+**
- **ADB** на PC
- **Frida server** на device

---

## 🔧 Шаг 1: Установка зависимостей

### На Windows PC:
```bash
pip install frida frida-tools requests
```

### Проверка:
```bash
frida-ps -U
# Должен показать список процессов на device
```

---

## 📱 Шаг 2: Установка Frida Server на Android Device

### 2.1 Скачать Frida Server
```bash
# Открыть https://github.com/frida/frida/releases
# Скачать файл вида: frida-server-VERSION-android-arm64.xz
```

### 2.2 Загрузить на device
```bash
# Распаковать
xz -d frida-server-VERSION-android-arm64.xz

# Загрузить на device
adb push frida-server-VERSION /data/local/tmp/
adb shell chmod +x /data/local/tmp/frida-server-VERSION
```

### 2.3 Запустить Frida Server
```bash
# Этот процесс должен работать постоянно в отдельном терминале
adb shell /data/local/tmp/frida-server-VERSION
```

Вывод должен быть пустой (это нормально — сервер слушает в фоне).

### 2.4 Проверка
В другом терминале:
```bash
frida-ps -U
# Должен показать процессы (если выше пусто — проблема с подключением)
```

---

## 🚀 Шаг 3: Запуск скрипта

### 3.1 Убедись что Frida server работает (см шаг 2.3)

### 3.2 Запустить скрипт
```bash
python frida_captcha_solver.py [DEVICE_ID]
```

Если не передавать device_id, используется автоматическое подключение к USB device.

---

## 🛠️ Файлы проекта

- **frida_captcha_solver.py** — Клиент Frida + обработка событий
- **frida_hook.js** — Перехват JS событий в WebView

---

## ❌ Troubleshooting

### "frida-ps -U" не показывает процессы
- Проверь что device подключен: `adb devices`
- Перезагрузи Frida server: убей процесс и запусти снова
- Проверь что device рутован (требуется для Frida server)

### "Failed to attach to com.vkontakte.android"
- Приложение не запущено → запустить вручную
- Процесс заморожен → перезагрузить приложение
- Проблемы с правами → перезагрузить device

### "Hook file not found"
- Удостовер что `frida_hook.js` в одной директории с `frida_captcha_solver.py`

---

## 🔍 Отладка

### Посмотреть что логирует hook
В `frida_hook.js` добавлены `console.log()` вызовы. Когда Frida перехватит событие, вывод будет в консоли `frida_captcha_solver.py`.

### Добавить дополнительное логирование
Отредактировать `frida_hook.js` и добавить:
```javascript
console.log("[DEBUG] Custom message:", variable);
```

Затем перезапустить скрипт.
