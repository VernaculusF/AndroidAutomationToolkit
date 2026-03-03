Окей. Коротко и по делу. Только **MVP**, без лишней хуйни.

---

## 🎯 Цель прототипа
Сделать Python-скрипт для решения **VK Captcha** (слайдер-пазл):
- Подключается к Android-устройству (USB + ADB)
- Подключается к WebView через Chrome DevTools Protocol (CDP)
- Извлекает `session_token` из капчи
- Отправляет задачу в 2captcha API (VkCaptchaTaskProxyless)
- Получает координату смещения слайдера
- Эмулирует свайп для решения капчи

---

## 📦 Этап 1: Подготовка

### Что нужно
- Android Studio (эмулятор) или реальный телефон с USB-отладкой
- Python 3.10+
- Библиотеки:
  ```bash
  pip install opencv-python pillow requests pychrome websocket-client
  ```
- API-ключ 2captcha (купить за 100–200 руб.)
- Chrome на Android с включенным remote debugging (для CDP)

### Проверка связи
```bash
adb devices
# Должен видеть устройство
```

---

## 🔧 Этап 2: Базовый модуль ADB

Класс для управления телефоном. Только самое нужное:

| Метод | Команда | Что делает |
|-------|---------|------------|
| `screenshot()` | `adb exec-out screencap -p` | Возвращает PNG |
| `tap(x, y)` | `adb shell input tap x y` | Тыкает в точку |
| `swipe(x1, y1, x2, y2, ms)` | `adb shell input swipe ...` | Ведёт пальцем |
| `xml_dump()` | `adb exec-out uiautomator dump /dev/tty` | Возвращает XML экрана |
| `forward_port(local, remote)` | `adb forward tcp:local tcp:remote` | Проброс порта для CDP |
| `enable_webview_debug()` | Настройки Chrome | Включает remote debugging |

---

## 🤖 Этап 3: Извлечение session_token

### Подключение к WebView через CDP

1. **Пробросить порт Chrome DevTools:**
   ```bash
   adb forward tcp:9222 localabstract:chrome_devtools_remote
   ```

2. **Подключиться к WebView и получить токен:**
   ```python
   import pychrome
   
   def extract_session_token():
       browser = pychrome.Browser(url="http://127.0.0.1:9222")
       tabs = browser.list_tab()
       
       # Найти вкладку с капчей (по URL или title)
       captcha_tab = [t for t in tabs if 'captcha' in t.url.lower()][0]
       tab = browser.new_tab(tab_id=captcha_tab.id)
       tab.start()
       
       # Попытка извлечь токен из разных источников
       token_paths = [
           "window.init.data.session_token",
           "window.captchaData.session_token",
           "document.querySelector('iframe').contentWindow.init.data.session_token",
           "window.__CAPTCHA_DATA__.session_token"
       ]
       
       token = None
       for path in token_paths:
           try:
               result = tab.Runtime.evaluate(expression=path)
               if result.get('result', {}).get('value'):
                   token = result['result']['value']
                   print(f"Токен найден через: {path}")
                   break
           except:
               continue
       
       # Альтернатива: поиск в iframe
       if not token:
           try:
               # Переключиться в iframe капчи
               frames = tab.Page.getFrameTree()
               for frame in frames.get('frameTree', {}).get('childFrames', []):
                   frame_id = frame['frame']['id']
                   result = tab.Runtime.evaluate(
                       expression="window.init.data.session_token",
                       contextId=frame_id
                   )
                   if result.get('result', {}).get('value'):
                       token = result['result']['value']
                       break
           except:
               pass
       
       tab.stop()
       return token
   ```

3. **Детектор капчи (дополнительно):**
   - OCR-поиск слов: `"Соберите слова"`, `"фрагменты"`, `"ползунок"`
   - Или проверка наличия iframe с капчей через CDP

---

## 📤 Этап 4: Модуль 2captcha для VK Captcha

```python
import requests
import time

def solve_vk_captcha(api_key, session_token):
    # 1. Создаём задачу VkCaptchaTaskProxyless
    payload = {
        "clientKey": api_key,
        "task": {
            "type": "VkCaptchaTaskProxyless",
            "websiteKey": session_token  # session_token из WebView
        }
    }
    
    resp = requests.post(
        "https://api.2captcha.com/createTask",
        json=payload
    ).json()
    
    if resp.get('errorId') != 0:
        print(f"Ошибка: {resp.get('errorDescription')}")
        return None
    
    task_id = resp['taskId']
    print(f"Задача создана: {task_id}")
    
    # 2. Ждём результат (опрос каждые 5 секунд)
    for _ in range(30):  # максимум 150 секунд
        time.sleep(5)
        
        result = requests.post(
            "https://api.2captcha.com/getTaskResult",
            json={
                "clientKey": api_key,
                "taskId": task_id
            }
        ).json()
        
        if result['status'] == 'processing':
            continue
        
        if result['status'] == 'ready':
            # solution содержит координату X для свайпа
            return result['solution']['answer']
        
        break
    
    return None
```

---

## 🖱️ Этап 5: Эмуляция свайпа для VK слайдера

```python
def apply_vk_slider_solution(adb, slider_offset):
    """
    slider_offset - смещение X в пикселях (или JSON с координатами)
    """
    # 1. Найти координаты слайдера через XML dump
    xml = adb.xml_dump()
    slider = find_slider_in_xml(xml)  # парсим XML, ищем slider
    
    # Координаты начала слайдера
    x_start = slider['x']  # например, 100
    y = slider['y']        # например, 800
    
    # 2. Вычислить конечную точку свайпа
    # slider_offset - это обычно строка типа "180" (пиксели)
    offset = int(slider_offset) if isinstance(slider_offset, str) else slider_offset
    x_end = x_start + offset
    
    # 3. Выполнить свайп (длительность 500-800мс для плавности)
    print(f"Свайп: ({x_start}, {y}) -> ({x_end}, {y})")
    adb.swipe(x_start, y, x_end, y, duration=600)
    
    # 4. Небольшая пауза перед проверкой результата
    time.sleep(1)

def find_slider_in_xml(xml):
    """
    Парсинг XML и поиск элемента слайдера.
    Признаки: class содержит "SeekBar", "Slider" или specific ID
    """
    import xml.etree.ElementTree as ET
    import re
    
    root = ET.fromstring(xml)
    
    # Варианты поиска слайдера (зависит от приложения)
    slider_classes = [
        "android.widget.SeekBar",
        "android.widget.Slider",
        "androidx.appcompat.widget.AppCompatSeekBar"
    ]
    
    slider = None
    for cls in slider_classes:
        slider = root.find(f".//node[@class='{cls}']") 
        if slider:
            break
    
    if slider:
        bounds = slider.get('bounds')  # Формат: [100,800][500,850]
        # Парсим координаты из строки bounds
        match = re.findall(r'\[(\d+),(\d+)\]', bounds)
        if match and len(match) == 2:
            x1, y1 = int(match[0][0]), int(match[0][1])
            x2, y2 = int(match[1][0]), int(match[1][1])
            
            # Вычисляем центр элемента
            x_center = (x1 + x2) // 2
            y_center = (y1 + y2) // 2
            
            return {'x': x1, 'y': y_center}  # Начало слайдера по X, центр по Y
    
    # ВАЖНО: Если слайдер не найден, возвращаем None
    # В тестах можно заменить на хардкод для отладки:
    # return {'x': 100, 'y': 825}  # ⚠️ Только для тестов!
    return None
```

---

## 🔄 Этап 6: Главный цикл

```python
import time

def main(api_key):
    adb = ADBController()
    
    # Настройка CDP подключения
    adb.forward_port(9222, "chrome_devtools_remote")
    
    while True:
        try:
            # 1. Проверяем наличие капчи (скриншот + OCR)
            img = adb.screenshot()
            if not detect_vk_captcha(img):
                time.sleep(1)
                continue
            
            print("VK Captcha обнаружена!")
            
            # 2. Извлекаем session_token через CDP
            token = extract_session_token()
            if not token:
                print("Не удалось извлечь session_token")
                time.sleep(5)
                continue
            
            print(f"session_token: {token[:20]}...")
            
            # 3. Отправляем в 2captcha
            solution = solve_vk_captcha(api_key, token)
            if not solution:
                print("Не удалось решить капчу")
                continue
            
            print(f"Решение получено: {solution}")
            
            # 4. Эмулируем свайп слайдера
            apply_vk_slider_solution(adb, solution)
            
            # 5. Пауза перед следующей проверкой
            time.sleep(5)
            
        except Exception as e:
            print(f"Ошибка: {e}")
            time.sleep(2)
```

---

## ✅ Чеклист готовности

- [ ] `ADBController` работает (скриншот, свайп, проброс порта)
- [ ] CDP подключение к Chrome WebView установлено
- [ ] `extract_session_token()` извлекает токен из WebView
- [ ] `solve_vk_captcha()` отправляет задачу и получает решение от 2captcha
- [ ] `apply_vk_slider_solution()` корректно двигает слайдер
- [ ] `detect_vk_captcha()` находит VK капчу на скриншоте
- [ ] Всё вместе работает в цикле

---

## 📝 Что показать заказчику
- Видео: скрипт сам находит капчу, сам решает, сам тыкает
- Код (можно показать структуру, но не отдавать)
- Срок на адаптацию под его задачу: **от 3 дней**

---

## 🧠 Итог
Этот план можно реализовать за **2–3 дня**. Он:
- **Специфичен для VK Captcha** (слайдер-пазл)
- Использует **CDP** для извлечения session_token
- Работает через **2captcha API** (VkCaptchaTaskProxyless)
- Эмулирует точный свайп через **ADB**
- Даёт **рабочий результат** для автоматизации

---

## 🚨 Важные моменты

1. **session_token обязателен** — без него 2captcha не решит VK капчу
2. **CDP требует Chrome** на Android с включенным remote debugging
3. **Координаты слайдера** нужно находить динамически (через XML dump)
4. **Прокси и User-Agent** должны совпадать (если используете VkCaptchaTask с прокси)

Следующий шаг: начать с реализации модуля CDP и извлечения токена.