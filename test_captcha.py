"""
test_captcha.py — Legacy тестовый сценарий (для внутреннего использования)

Алгоритм:
  1. Вызвать VK API captcha.force → получить ошибку 14 с captcha_sid + captcha_img
  2. Отправить captcha_img в 2captcha (ImageToTextTask)
  3. Дождаться решения
  4. Повторить исходный запрос с captcha_sid + captcha_key

Использование:
  python test_captcha.py --token VK_ACCESS_TOKEN
  python test_captcha.py  # используется токен из config.json
"""

import json
import time
import requests
import argparse
import os
import sys
from typing import Optional

# ─── Конфигурация ────────────────────────────────────────────────────────────

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(SCRIPT_DIR, "config.json")

TWO_CAPTCHA_URL = "https://api.2captcha.com"

# ─── Утилиты ─────────────────────────────────────────────────────────────────

def load_config() -> dict:
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def vk_api(method: str, params: dict) -> dict:
    """Выполнить запрос к VK API"""
    params.setdefault("v", "5.199")
    r = requests.get(f"https://api.vk.com/method/{method}", params=params, timeout=15)
    r.raise_for_status()
    return r.json()


# ─── 2captcha ────────────────────────────────────────────────────────────────

def get_captcha_image_data(session_token: str) -> Optional[dict]:
    """
    Вызвать captchaNotRobot.getContent чтобы получить image + steps для VKCaptchaImageTask.
    
    Returns:
        {"image": base64_str, "steps": [...]} или None
    """
    print(f"  [VK] Запрашиваем captchaNotRobot.getContent...")
    try:
        resp = requests.get(
            "https://api.vk.com/method/captchaNotRobot.getContent",
            params={"v": "5.199", "session_token": session_token},
            timeout=15
        ).json()
        print(f"  [VK] Ответ getContent: {json.dumps(resp, ensure_ascii=False)[:200]}")
        
        if "response" in resp:
            return resp["response"]
        else:
            print(f"  [VK] ✗ Ошибка: {resp.get('error', {}).get('error_msg', resp)}")
            return None
    except Exception as e:
        print(f"  [VK] ✗ Ошибка запроса: {e}")
        return None


def solve_vk_captcha_image(api_key: str, image_b64: str, steps: list) -> Optional[dict]:
    """
    Решить VK slider-капчу через 2captcha VKCaptchaImageTask (без прокси).

    Returns:
        solution dict с полями best_step, answer, solution или None
    """
    payload = {
        "clientKey": api_key,
        "task": {
            "type": "VKCaptchaImageTask",
            "image": image_b64,
            "steps": steps,
        }
    }

    print("  [2captcha] Отправляем задачу VKCaptchaImageTask...")

    try:
        resp = requests.post(
            f"{TWO_CAPTCHA_URL}/createTask", json=payload, timeout=30
        ).json()
    except Exception as e:
        print(f"  [2captcha] ✗ Ошибка запроса: {e}")
        return None

    if resp.get("errorId") != 0:
        print(f"  [2captcha] ✗ Ошибка создания: {resp.get('errorCode')} — {resp.get('errorDescription')}")
        return None

    task_id = resp["taskId"]
    print(f"  [2captcha] Задача создана: {task_id}")

    for attempt in range(1, 37):
        time.sleep(5)
        try:
            result = requests.post(
                f"{TWO_CAPTCHA_URL}/getTaskResult",
                json={"clientKey": api_key, "taskId": task_id},
                timeout=30
            ).json()
        except Exception as e:
            print(f"  [2captcha] Ошибка запроса: {e}")
            continue

        if result.get("errorId") != 0:
            print(f"  [2captcha] ✗ Ошибка: {result.get('errorCode')} — {result.get('errorDescription')}")
            return None

        if result.get("status") == "ready":
            sol = result.get("solution", {})
            print(f"  [2captcha] ✓ Решение получено!")
            print(f"  [2captcha]   best_step: {sol.get('best_step')}")
            print(f"  [2captcha]   answer:    {str(sol.get('answer', ''))[:60]}...")
            return sol

        print(f"  [2captcha] Ожидание... ({attempt}/36)")

    print("  [2captcha] ✗ Таймаут")
    return None


def submit_token_to_vk_id(redirect_uri: str, solved_token: str) -> Optional[str]:
    """
    После получения решения от 2captcha, нужно завершить OAuth-flow VK ID.
    
    VK показывает капчу через redirect_uri → id.vk.com/not_robot_captcha
    После решения VK ожидает POST с solved токеном.
    
    Returns:
        Финальный captcha_key для VK API или None
    """
    from urllib.parse import urlparse, parse_qs, urlencode
    
    parsed = urlparse(redirect_uri)
    qs     = parse_qs(parsed.query)
    session_token = qs.get("session_token", [None])[0]
    domain        = qs.get("domain", ["vk.com"])[0]

    if not session_token:
        return None

    print("  [VK ID] Отправляем решение в id.vk.com...")

    # Endpoint для передачи решения
    try:
        resp = requests.post(
            "https://id.vk.com/not_robot_captcha",
            data={
                "domain":        domain,
                "session_token": session_token,
                "token":         solved_token,
                "variant":       "popup",
            },
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Origin":       "https://id.vk.com",
                "Referer":      redirect_uri,
                "User-Agent":   (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/122.0.0.0 Safari/537.36"
                ),
            },
            timeout=15,
            allow_redirects=False,
        )
        print(f"  [VK ID] Status: {resp.status_code}")
        print(f"  [VK ID] Headers: {dict(resp.headers)}")
        print(f"  [VK ID] Body: {resp.text[:500]}")
        
        # Ищем финальный токен в теле ответа или заголовках
        try:
            j = resp.json()
            print(f"  [VK ID] JSON: {json.dumps(j, ensure_ascii=False)[:300]}")
            return j.get("token") or j.get("captcha_key") or j.get("key")
        except Exception:
            pass
            
        # Если редирект — ищем токен в Location
        location = resp.headers.get("Location", "")
        if location:
            loc_parsed = urlparse(location)
            loc_qs = parse_qs(loc_parsed.query)
            return (loc_qs.get("token", [None])[0] or
                    loc_qs.get("captcha_key", [None])[0])
        
        return None
        
    except Exception as e:
        print(f"  [VK ID] ✗ Ошибка: {e}")
        return None


def solve_vk_captcha_with_proxy(api_key: str, redirect_uri: str,
                                 proxy: dict, proxy_type: str = "http",
                                 user_agent: str = (
                                     "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                                     "AppleWebKit/537.36 (KHTML, like Gecko) "
                                     "Chrome/122.0.0.0 Safari/537.36"
                                 )) -> Optional[str]:
    """
    Решить VK slider-капчу через 2captcha VKCaptchaTask (требует внешний прокси).
    """
    payload = {
        "clientKey": api_key,
        "task": {
            "type": "VKCaptchaTask",
            "redirectUri": redirect_uri,
            "userAgent": user_agent,
            "proxyType": proxy_type,
            "proxyAddress": proxy["address"],
            "proxyPort": proxy["port"],
        }
    }
    if proxy.get("login"):
        payload["task"]["proxyLogin"] = proxy["login"]
    if proxy.get("password"):
        payload["task"]["proxyPassword"] = proxy["password"]

    print("  [2captcha] Отправляем задачу VKCaptchaTask (с прокси)...")
    try:
        resp = requests.post(
            f"{TWO_CAPTCHA_URL}/createTask", json=payload, timeout=30
        ).json()
    except Exception as e:
        print(f"  [2captcha] ✗ Ошибка запроса: {e}")
        return None

    if resp.get("errorId") != 0:
        print(f"  [2captcha] ✗ Ошибка создания: {resp.get('errorCode')} — {resp.get('errorDescription')}")
        return None

    task_id = resp["taskId"]
    print(f"  [2captcha] Задача создана: {task_id}")

    for attempt in range(1, 37):
        time.sleep(5)
        try:
            result = requests.post(
                f"{TWO_CAPTCHA_URL}/getTaskResult",
                json={"clientKey": api_key, "taskId": task_id},
                timeout=30
            ).json()
        except Exception as e:
            print(f"  [2captcha] Ошибка: {e}")
            continue

        if result.get("errorId") != 0:
            print(f"  [2captcha] ✗ Ошибка: {result.get('errorCode')} — {result.get('errorDescription')}")
            return None

        if result.get("status") == "ready":
            sol = result.get("solution", {})
            token = sol.get("token")
            print(f"  [2captcha] ✓ Решение получено!")
            print(f"  [2captcha]   Полный solution: {json.dumps(sol, ensure_ascii=False)}")
            # Если есть preview (VKCaptchaImageTask) — сохраняем и открываем
            if sol.get("preview"):
                import base64 as _b64
                preview_path = os.path.join(SCRIPT_DIR, "captcha_solved_preview.png")
                with open(preview_path, "wb") as pf:
                    pf.write(_b64.b64decode(sol["preview"]))
                import subprocess
                subprocess.Popen(["explorer", preview_path])
                print(f"  [2captcha]   Результат сохранён: {preview_path}")
            return token

        print(f"  [2captcha] Ожидание... ({attempt}/36)")

    print("  [2captcha] ✗ Таймаут")
    return None


# ─── Основной цикл ───────────────────────────────────────────────────────────

def test_captcha_force(access_token: str, api_key: str, config: dict = {}):
    """
    Принудительно вызвать капчу, решить её и повторить запрос.
    """
    print("=" * 60)
    print("Шаг 1: Вызов captcha.force")
    print("=" * 60)

    resp = vk_api("captcha.force", {"access_token": access_token})
    print(f"Ответ: {json.dumps(resp, ensure_ascii=False, indent=2)}")

    error = resp.get("error", {})
    error_code = error.get("error_code")

    if error_code != 14:
        print(f"\n⚠ Ожидали ошибку 14 (captcha), получили: {error_code}")
        print("  Возможные причины:")
        print("  - Токен не тот или уже «прогрет» (капча не всегда срабатывает)")
        print("  - Метод вернул другую ошибку")
        print("\nСовет: попробуйте другой токен или подождите немного.")
        return

    captcha_sid   = error.get("captcha_sid")
    captcha_img   = error.get("captcha_img")
    redirect_uri  = error.get("redirect_uri")

    print(f"\n✓ Получена капча!")
    print(f"  captcha_sid:  {captcha_sid}")
    print(f"  captcha_img:  {captcha_img}")
    print(f"  redirect_uri: {redirect_uri[:80] if redirect_uri else 'нет'}...")

    # Открываем redirect_uri в браузере для визуальной проверки типа капчи.
    # ВАЖНО: это потребляет токен — поэтому запрашиваем НОВУЮ капчу для решения.
    if redirect_uri:
        import webbrowser
        print(f"\n  🌐 Открываем капчу в браузере для просмотра: {redirect_uri[:80]}...")
        print("     (Смотрите что показывает VK, затем нажмите Enter)")
        webbrowser.open(redirect_uri)
        input("     >>> Нажмите Enter после просмотра чтобы запросить новую капчу для решения...")

    print("\n  Запрашиваем новую kapча для решения (старый токен уже просмотрен)...")
    resp2 = vk_api("captcha.force", {"access_token": access_token})
    error2 = resp2.get("error", {})
    if error2.get("error_code") != 14:
        print(f"  ✗ Не удалось получить вторую капчу: {error2}")
        return
    captcha_sid  = error2.get("captcha_sid")
    redirect_uri = error2.get("redirect_uri")
    print(f"  ✓ Новая капча: captcha_sid={captcha_sid}")
    print("\n" + "=" * 60)
    print("Шаг 2: Решение через VKCaptchaTask (прямая отправка)")
    print("=" * 60)

    ext_proxy_str  = config.get("ext_proxy", "")
    ext_proxy_type = config.get("ext_proxy_type", "http")

    if not ext_proxy_str:
        print("✗ ext_proxy не задан в config.json")
        return

    # Парсим ip:port:login:password
    parts = ext_proxy_str.split(":")
    if len(parts) == 4:
        ext_proxy = {"address": parts[0], "port": int(parts[1]),
                     "login": parts[2], "password": parts[3]}
    elif "@" in ext_proxy_str:
        auth, host = ext_proxy_str.rsplit("@", 1)
        hp = host.rsplit(":", 1)
        ap = auth.split(":", 1)
        ext_proxy = {"address": hp[0], "port": int(hp[1]),
                     "login": ap[0], "password": ap[1] if len(ap) > 1 else ""}
    else:
        hp = ext_proxy_str.rsplit(":", 1)
        ext_proxy = {"address": hp[0], "port": int(hp[1])}

    captcha_key = solve_vk_captcha_with_proxy(
        api_key, redirect_uri, ext_proxy, ext_proxy_type
    )

    if not captcha_key:
        print("\n✗ Не удалось получить решение")
        return

    if not captcha_key:
        print("\n✗ Не удалось получить решение")
        return

    print("\n" + "=" * 60)
    print("Шаг 3: Проверка токена на реальном методе")
    print("=" * 60)
    print(f"  captcha_key: {captcha_key[:60]}...")

    # captcha.force ВСЕГДА возвращает новую капчу — это тестовый метод.
    # Проверяем на реальном методе users.get с captcha_sid + captcha_key.
    print("\n  [3a] Повтор captcha.force с решением...")
    retry_resp = vk_api("captcha.force", {
        "access_token": access_token,
        "captcha_sid": captcha_sid,
        "captcha_key": captcha_key,
    })
    retry_code = retry_resp.get("error", {}).get("error_code")
    print(f"  Ответ: error_code={retry_code}")
    if retry_code == 14:
        new_sid  = retry_resp["error"].get("captcha_sid")
        print("  ✗ captcha.force снова требует капчу (ожидаемо — это debug-метод)")
        print(f"    Новый captcha_sid: {new_sid}")
    else:
        print(f"  ✓ Капча принята (код {retry_code})")

    print("\n  [3b] Запрос users.get (реальный метод) с captcha_sid + captcha_key...")
    users_resp = vk_api("users.get", {
        "access_token": access_token,
        "user_ids":     "1",
        "captcha_sid":  captcha_sid,
        "captcha_key":  captcha_key,
    })
    users_code = users_resp.get("error", {}).get("error_code")
    print(f"  Ответ: {json.dumps(users_resp, ensure_ascii=False)[:300]}")

    if users_code == 14:
        print("\n  ✗ users.get тоже требует капчу — токен не принят")
    elif users_code:
        print(f"\n  ✓ Капча принята! users.get вернул другую ошибку ({users_code})")
    elif users_resp.get("response"):
        print("\n  ✓✓ УСПЕХ! Капча решена, users.get выполнен успешно!")
    else:
        print(f"\n  ? Неожиданный ответ")


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Тест решения VK капчи через captcha.force")
    parser.add_argument("--token", type=str, help="VK access_token")
    parser.add_argument("--api-key", type=str, help="API ключ 2captcha")
    args = parser.parse_args()

    config = load_config()

    api_key = args.api_key or config.get("api_key", "")
    access_token = args.token or config.get("vk_access_token", "")

    if not api_key:
        print("✗ API ключ 2captcha не указан!")
        print("  Добавьте в config.json: { \"api_key\": \"ваш_ключ\" }")
        print("  или передайте через --api-key")
        sys.exit(1)

    if not access_token:
        print("✗ VK access_token не указан!")
        print("  Добавьте в config.json: { \"vk_access_token\": \"ваш_токен\" }")
        print("  или передайте через --token")
        print()
        print("  Как получить токен:")
        print("  1. Откройте https://vkhost.github.io/")
        print("  2. Выберите «VK Admin» → «Получить»")
        print("  3. Разрешите доступ → скопируйте токен из URL")
        sys.exit(1)

    test_captcha_force(access_token, api_key, config)


if __name__ == "__main__":
    main()
