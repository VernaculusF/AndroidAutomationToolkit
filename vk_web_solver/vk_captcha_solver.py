"""
VK Captcha Web Solver
=====================
Реализация по руководству 2captcha:
https://2captcha.com/ru/blog/vk-captcha-solver

Этапы:
1. Запуск браузера с прокси (SeleniumBase)
2. Переход к форме авторизации VK
3. Извлечение session_token из iframe капчи
4. Отправка задачи VkCaptchaTask в 2captcha API
5. Получение решения

Требования:
  pip install -r requirements.txt

Использование:
  python vk_captcha_solver.py
  python vk_captcha_solver.py --login 1053893238 --proxy user:pass@1.2.3.4:8080
"""

import json
import sys
import time
import argparse
import requests
from pprint import pprint
from seleniumbase import SB
from selenium.webdriver.common.by import By


# ─────────────────────────────────────────────────────────
# Конфигурация
# ─────────────────────────────────────────────────────────

def load_config(path: str = "config.json") -> dict:
    """Загрузить конфигурацию из файла"""
    import os
    # Если путь относительный — ищем рядом со скриптом
    if not os.path.isabs(path):
        script_dir = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(script_dir, path)
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def parse_proxy(proxy_str: str) -> dict:
    """
    Разобрать строку прокси на компоненты.
    
    Форматы:
      login:password@address:port
      address:port
    """
    result = {}
    
    if "@" in proxy_str:
        auth, host = proxy_str.rsplit("@", 1)
        parts = auth.split(":", 1)
        result["login"] = parts[0]
        result["password"] = parts[1] if len(parts) > 1 else ""
    else:
        host = proxy_str
    
    host_parts = host.rsplit(":", 1)
    result["address"] = host_parts[0]
    result["port"] = int(host_parts[1]) if len(host_parts) > 1 else 8080
    
    return result


# ─────────────────────────────────────────────────────────
# Этап 1: Запуск браузера с прокси
# ─────────────────────────────────────────────────────────

def start_browser_and_navigate(sb, login: str, proxy: str):
    """
    Открыть VK, нажать «Войти», выбрать вход по логину,
    ввести логин и отправить форму — чтобы вызвать капчу.
    """
    url = "https://vk.com"
    
    print(f"[1] Открываем {url}")
    sb.open(url)
    time.sleep(3)
    
    # ── Этап 2: Переходим к форме авторизации ──
    print("[2] Нажимаем «Войти»")
    
    try:
        # Кнопка «Войти» на главной
        sb.click(
            '#TOP_SOCIAL_CONNECT_WRAP > div > div > div.VkIdSdk__buttonText_RichButton'
            , timeout=10
        )
    except Exception:
        try:
            # Альтернативная кнопка
            sb.click(
                '#START_QR_PAGE > div > div.vkuiPanel__centered > div > button:nth-child(8) > span'
                , timeout=10
            )
        except Exception:
            print("  ⚠ Не удалось найти кнопку «Войти», ждём 10 сек...")
            time.sleep(10)
    
    time.sleep(2)
    
    # Выбираем вход по логину (не по QR)
    print("[2] Выбираем вход по логину")
    try:
        sb.click(
            "#ENTER_LOGIN_PAGE > div > form > div.PhoneMaskBuilder-module_phoneMaskBuilder__Xhp8T"
            " > div.vkuiSegmentedControl__host.vkuiSegmentedControl__sizeL.vkuiRootComponent__host"
            " > div > label:nth-child(3)"
            , timeout=10
        )
    except Exception:
        print("  ⚠ Переключатель логина не найден, продолжаем...")
        time.sleep(3)
    
    time.sleep(1)
    
    # Вводим логин
    print(f"[2] Вводим логин: {login}")
    try:
        sb.type('input[name="login"]', login, timeout=10)
    except Exception:
        print("  ⚠ Поле логина не найдено")
        return
    
    time.sleep(1)
    
    # Нажимаем «Продолжить»
    print("[2] Отправляем форму")
    try:
        sb.click(
            '#ENTER_LOGIN_PAGE > div > form > button.vkuiInternalTappable'
            '.vkuiButton__host.vkuiButton__sizeL.vkuiButton__modePrimary'
            '.vkuiButton__appearanceAccent.vkuiButton__stretched'
            , timeout=10
        )
    except Exception:
        try:
            # Fallback: любая primary кнопка
            sb.click('button[type="submit"]', timeout=5)
        except Exception:
            print("  ⚠ Кнопка отправки не найдена")
    
    print("[2] Ждём появления капчи (10 сек)...")
    time.sleep(10)


# ─────────────────────────────────────────────────────────
# Этап 3: Извлечение session_token
# ─────────────────────────────────────────────────────────

def extract_session_token(sb) -> str | None:
    """
    Находим iframe капчи, переключаемся в него,
    извлекаем window.init.data.session_token
    """
    print("[3] Ищем iframe с капчей...")
    
    try:
        frame = sb.find_element(By.TAG_NAME, 'iframe', timeout=30)
        print("  ✓ Капчу вижу")
    except Exception:
        print("  ✗ iframe капчи не найден")
        print("  Совет: капча может не появиться с первого раза.")
        print("  Перезапустите скрипт или сделайте несколько попыток входа.")
        return None
    
    sb.switch_to_frame(frame)
    
    # Извлекаем session_token
    token = sb.execute_script('return window.init.data.session_token')
    
    if token:
        print(f"  ✓ session_token: {token[:50]}...")
    else:
        print("  ✗ session_token не найден")
        # Пробуем альтернативные пути
        for alt_path in [
            'return window.captchaData && window.captchaData.session_token',
            'return window.__CAPTCHA_DATA__ && window.__CAPTCHA_DATA__.session_token',
        ]:
            try:
                token = sb.execute_script(alt_path)
                if token:
                    print(f"  ✓ session_token (alt): {token[:50]}...")
                    break
            except Exception:
                continue
    
    # Возвращаемся из iframe
    sb.switch_to_default_content()
    
    return token


# ─────────────────────────────────────────────────────────
# Этап 4: Отправка задачи в 2captcha
# ─────────────────────────────────────────────────────────

def create_captcha_task(api_key: str, session_token: str, 
                        user_agent: str, proxy: dict, 
                        proxy_type: str = "http") -> int | None:
    """
    Формируем и отправляем VkCaptchaTask в 2Captcha API.
    
    Args:
        api_key: Ключ 2captcha
        session_token: Токен из iframe капчи
        user_agent: User-Agent браузера
        proxy: Словарь прокси {address, port, login?, password?}
        proxy_type: Тип прокси (http/https/socks5)
    
    Returns:
        taskId или None
    """
    # Формируем redirectUri из session_token
    redirect_uri = (
        f"https://id.vk.com/not_robot_captcha?"
        f"domain=vk.com&session_token={session_token}&variant=popup&blank=1"
    )
    
    payload = {
        "clientKey": api_key,
        "task": {
            "type": "VkCaptchaTask",
            "redirectUri": redirect_uri,
            "userAgent": user_agent,
            "proxyType": proxy_type,
            "proxyAddress": proxy["address"],
            "proxyPort": proxy["port"],
        }
    }
    
    # Добавляем авторизацию прокси если есть
    if proxy.get("login"):
        payload["task"]["proxyLogin"] = proxy["login"]
    if proxy.get("password"):
        payload["task"]["proxyPassword"] = proxy["password"]
    
    print("[4] Отправляем задачу в 2captcha...")
    print("    type: VkCaptchaTask")
    print(f"    proxy: {proxy['address']}:{proxy['port']}")
    print(f"    userAgent: {user_agent[:60]}...")
    
    try:
        response = requests.post(
            "https://api.2captcha.com/createTask",
            json=payload,
            timeout=30
        ).json()
        
        pprint(response)
        
        if response.get("errorId") == 0:
            task_id = response["taskId"]
            print(f"  ✓ Задача создана: {task_id}")
            return task_id
        else:
            print(f"  ✗ Ошибка: {response.get('errorCode')} - {response.get('errorDescription')}")
            return None
            
    except Exception as e:
        print(f"  ✗ Ошибка запроса: {e}")
        return None


# ─────────────────────────────────────────────────────────
# Этап 5: Ожидание решения
# ─────────────────────────────────────────────────────────

def wait_for_result(api_key: str, task_id: int, 
                    max_attempts: int = 30, 
                    interval: int = 5) -> dict | None:
    """
    Опрашиваем getTaskResult пока не получим решение.
    
    Args:
        api_key: Ключ 2captcha
        task_id: ID задачи
        max_attempts: Макс. кол-во попыток
        interval: Интервал между запросами (сек)
    
    Returns:
        Объект solution или None
    """
    print(f"[5] Ожидание решения (taskId={task_id})...")
    
    for attempt in range(1, max_attempts + 1):
        time.sleep(interval)
        
        try:
            data = {
                "clientKey": api_key,
                "taskId": task_id
            }
            
            result = requests.post(
                "https://api.2captcha.com/getTaskResult",
                json=data,
                timeout=30
            ).json()
            
            if result.get("errorId") != 0:
                print(f"  ✗ Ошибка: {result.get('errorCode')} - {result.get('errorDescription')}")
                return None
            
            status = result.get("status")
            
            if status == "processing":
                print(f"    Ожидание... ({attempt}/{max_attempts})")
                continue
            
            if status == "ready":
                print("  ✓ Решение получено!")
                pprint(result)
                return result.get("solution")
            
        except Exception as e:
            print(f"    Ошибка запроса: {e}")
            continue
    
    print("  ✗ Таймаут ожидания решения")
    return None


# ─────────────────────────────────────────────────────────
# Главная функция
# ─────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="VK Captcha Web Solver")
    parser.add_argument("--login", type=str, help="VK ID для входа")
    parser.add_argument("--proxy", type=str, help="Прокси: login:pass@ip:port")
    parser.add_argument("--proxy-type", type=str, default="http", 
                        help="Тип прокси: http/https/socks5")
    parser.add_argument("--api-key", type=str, help="API ключ 2captcha")
    parser.add_argument("--config", type=str, default="config.json", 
                        help="Путь к конфигу")
    args = parser.parse_args()
    
    # Загрузка конфига
    config = load_config(args.config)
    
    api_key = args.api_key or config.get("api_key", "")
    login = args.login or config.get("vk_login", "79991253491")
    proxy_str = args.proxy or config.get("proxy", "")
    proxy_type = args.proxy_type or config.get("proxy_type", "http")
    
    if not api_key:
        print("✗ API ключ 2captcha не указан!")
        print("  Укажите через --api-key или в config.json")
        sys.exit(1)
    
    if not proxy_str or proxy_str == "login:password@ip:port":
        print("✗ Прокси не указан!")
        print("  Укажите через --proxy или в config.json")
        print("  Формат: login:password@ip:port")
        sys.exit(1)
    
    # Парсим прокси
    proxy = parse_proxy(proxy_str)
    
    print("=" * 60)
    print("VK Captcha Web Solver (по руководству 2captcha)")
    print("=" * 60)
    print(f"  Login:  {login}")
    print(f"  Proxy:  {proxy['address']}:{proxy['port']}")
    print(f"  Type:   {proxy_type}")
    print(f"  API:    {api_key[:8]}...")
    print("=" * 60)
    
    # ── Этап 1: Запуск браузера ──
    # Формируем прокси строку для SeleniumBase
    if proxy.get("login"):
        sb_proxy = f"{proxy['login']}:{proxy['password']}@{proxy['address']}:{proxy['port']}"
    else:
        sb_proxy = f"{proxy['address']}:{proxy['port']}"
    
    with SB(
        uc=True,           # undetected-chromedriver
        proxy=sb_proxy,
        headless=False,    # Показываем браузер
    ) as sb:
        
        # Фиксируем user-agent (должен совпадать в браузере и в API-запросе!)
        user_agent = sb.execute_script("return navigator.userAgent")
        print(f"  UA: {user_agent[:70]}...")
        
        # ── Этап 2: Навигация к форме входа ──
        start_browser_and_navigate(sb, login, proxy_str)
        
        # ── Этап 3: Извлечение session_token ──
        session_token = extract_session_token(sb)
        
        if not session_token:
            print("\n✗ Не удалось получить session_token")
            print("  Возможные причины:")
            print("  - Капча не появилась (хорошие прокси)")
            print("  - Изменилась структура страницы VK")
            print("  - Перезапустите скрипт и попробуйте снова")
            input("\nНажмите Enter для закрытия...")
            return
        
        # ── Этап 4: Отправка в 2captcha ──
        task_id = create_captcha_task(
            api_key=api_key,
            session_token=session_token,
            user_agent=user_agent,
            proxy=proxy,
            proxy_type=proxy_type
        )
        
        if not task_id:
            print("\n✗ Не удалось создать задачу")
            input("\nНажмите Enter для закрытия...")
            return
        
        # ── Этап 5: Ожидание решения ──
        solution = wait_for_result(api_key, task_id)
        
        if solution:
            print("\n" + "=" * 60)
            print("✓ КАПЧА РЕШЕНА!")
            print("=" * 60)
            print(f"  Token: {solution.get('token', 'N/A')[:60]}...")
            print("\nОбъект solution:")
            pprint(solution)
        else:
            print("\n✗ Не удалось решить капчу")
        
        input("\nНажмите Enter для закрытия браузера...")


if __name__ == "__main__":
    main()
