#!/usr/bin/env python3
"""
Frida WebView Event Collector (example)
Перехватывает JS события из приложения на Android и демонстрирует внешнюю интеграцию.
"""

import frida
import sys
import time
import requests
import json
import re
import os
from threading import Thread, Event
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent


def load_config(path: Path) -> dict:
    """Загрузить конфиг с безопасными дефолтами."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


_config = load_config(SCRIPT_DIR / "config.json")

# 2captcha API конфигурация (берется из config.json или ENV)
API_KEY_2CAPTCHA = os.getenv("TWO_CAPTCHA_API_KEY") or _config.get("api_key", "")
EXT_PROXY = os.getenv("EXT_PROXY") or _config.get("ext_proxy", "")

# Device конфигурация (можно передать как аргумент)
DEVICE_ID = os.getenv("ADB_DEVICE_ID") or _config.get("adb_device", "")


class FridaCaptchaSolver:
    def __init__(self, device_id=None):
        self.device_id = device_id or (DEVICE_ID or None)
        self.session_token = None
        self.captcha_detected = Event()
        self.solution = None
        self.device = None
        self.session = None
        self.script = None
        
    def connect_device(self):
        """Подключиться к Frida на device"""
        if self.device_id:
            print(f"[*] Connecting to device {self.device_id}...")
            try:
                # Подключиться к USB device
                self.device = frida.get_device(self.device_id)
                print(f"[+] Device connected: {self.device}")
                return
            except Exception as e:
                print(f"[-] Failed to connect: {e}")

        print("[*] Trying to get USB device automatically...")
        try:
            self.device = frida.get_usb_device(timeout=10)
            print(f"[+] USB Device found: {self.device}")
        except Exception as e2:
            print(f"[-] Failed: {e2}")
            raise
    
    def load_hook(self):
        """Загрузить Frida hook в процесс VK"""
        print("[*] Attaching to com.vkontakte.android...")
        
        try:
            # Попытка прикрепиться к уже запущенному процессу
            self.session = self.device.attach("com.vkontakte.android")
            print("[+] Attached to running VK process")
        except Exception as e:
            print(f"[!] Process not running, spawning it: {e}")
            try:
                pid = self.device.spawn("com.vkontakte.android")
                self.session = self.device.attach(pid)
                self.device.resume(pid)
                print(f"[+] Spawned VK process (PID {pid})")
            except Exception as e2:
                print(f"[-] Failed to spawn: {e2}")
                raise
        
        # Загрузить JS hook
        hook_path = Path(__file__).parent / "frida_hook.js"
        if not hook_path.exists():
            print(f"[-] Hook file not found: {hook_path}")
            print("[!] Creating default hook...")
            script_code = self._get_default_hook()
        else:
            with open(hook_path, 'r', encoding='utf-8') as f:
                script_code = f.read()
        
        self.script = self.session.create_script(script_code)
        self.script.on('message', self._on_message)
        self.script.on('destroyed', lambda: print("[!] Script destroyed"))
        
        try:
            self.script.load()
            print("[+] Frida hook loaded successfully")
        except Exception as e:
            print(f"[-] Failed to load hook: {e}")
            raise
    
    def _get_default_hook(self):
        """Возвращает дефолтный hook если файл не найден"""
        return """
console.log("[*] Default Frida hook loaded");

if (typeof window !== 'undefined') {
    if (window.vkBridge) {
        var originalSend = window.vkBridge.send;
        window.vkBridge.send = function(method, params, callback) {
            console.log("[BRIDGE]", method, JSON.stringify(params));
            return originalSend.call(this, method, params, callback);
        };
    }
    
    if (typeof fetch !== 'undefined') {
        var originalFetch = window.fetch;
        window.fetch = function(...args) {
            var url = args[0];
            if (typeof url === 'string' && url.includes('/api/')) {
                console.log("[FETCH]", url);
            }
            return originalFetch.apply(this, args);
        };
    }
}
console.log("[*] Hook ready");
"""
    
    def _on_message(self, message, data):
        """Обработка сообщений из Frida скрипта"""
        if message['type'] == 'send':
            payload = message['payload']
            print(f"[Frida] {payload}")
            
            # Парсим сообщение и ищем параметры капчи
            msg_str = str(payload)
            
            # Признаки капчи в сообщении
            if 'session_token' in msg_str or 'CAPTCHA' in msg_str:
                token = self._extract_token(msg_str)
                if token:
                    self.session_token = token
                    print(f"[!] SESSION TOKEN FOUND: {token[:20]}...")
                    self.captcha_detected.set()
            
            # Также проверяем параметры запроса
            if 'captcha_key' in msg_str:
                print(f"[!] CAPTCHA_KEY detected in message")
        
        elif message['type'] == 'error':
            print(f"[Frida Error] {message.get('stack', message)}")
    
    def _extract_token(self, message_str):
        """Извлечь session_token из сообщения"""
        patterns = [
            r'"session_token":"([^"]+)"',
            r"'session_token':'([^']+)'",
            r'session_token["\']?\s*:\s*["\']([^"\']+)["\']',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, message_str)
            if match:
                return match.group(1)
        
        return None
    
    def solve_captcha(self):
        """Отправить капчу в 2captcha и получить решение"""
        if not self.session_token:
            print("[-] No session token")
            return None
        
        print(f"[*] Sending to 2captcha (session_token: {self.session_token[:20]}...)")
        
        if not API_KEY_2CAPTCHA:
            print("[-] Missing 2captcha API key (set in config.json or TWO_CAPTCHA_API_KEY)")
            return None

        payload = {
            "clientKey": API_KEY_2CAPTCHA,
            "task": {
                "type": "VKCaptchaTaskProxyless",
                "websiteKey": self.session_token,
            }
        }

        if EXT_PROXY:
            parts = EXT_PROXY.split(":")
            if len(parts) >= 2:
                payload["task"]["type"] = "VKCaptchaTask"
                payload["task"]["proxyType"] = _config.get("ext_proxy_type", "http")
                payload["task"]["proxyAddress"] = parts[0]
                payload["task"]["proxyPort"] = int(parts[1])
                if len(parts) >= 4:
                    payload["task"]["proxyLogin"] = parts[2]
                    payload["task"]["proxyPassword"] = parts[3]
        
        try:
            resp = requests.post(
                "https://api.2captcha.com/createTask",
                json=payload,
                timeout=15
            ).json()
            
            if resp.get('errorId') != 0:
                print(f"[-] 2captcha error: {resp.get('errorDescription')}")
                return None
            
            task_id = resp['taskId']
            print(f"[+] Task created (ID: {task_id})")
            
            # Ждём решение
            for attempt in range(60):  # 5 минут максимум
                time.sleep(5)
                
                result = requests.post(
                    "https://api.2captcha.com/getTaskResult",
                    json={
                        "clientKey": API_KEY_2CAPTCHA,
                        "taskId": task_id
                    },
                    timeout=15
                ).json()
                
                if result['status'] == 'processing':
                    elapsed = (attempt + 1) * 5
                    print(f"[...] Solving... ({elapsed}s)")
                    continue
                
                if result['status'] == 'ready':
                    solution = result['solution']['answer']
                    print(f"[+] SOLUTION READY: {solution}")
                    self.solution = solution
                    return solution
                
                print(f"[!] Unexpected status: {result}")
                break
        
        except Exception as e:
            print(f"[-] Error: {e}")
        
        return None
    
    def inject_solution(self):
        """Inject решение капчи обратно в приложение"""
        if not self.solution:
            print("[-] No solution to inject")
            return False
        
        inject_script = f"""
(function() {{
    console.log("[INJECT] Injecting solution: {self.solution}");
    
    // Способ 1: Используем vkBridge
    if (window.vkBridge) {{
        window.vkBridge.send("VK.Captcha.onSuccess", {{
            captcha_key: "{self.solution}"
        }}, function(data) {{
            console.log("[INJECT] vkBridge response:", data);
        }});
        return true;
    }}
    
    // Способ 2: Ищем input field и отправляем форму
    var inputs = document.querySelectorAll('input[name="captcha_key"], input[data-captcha]');
    for (var i = 0; i < inputs.length; i++) {{
        inputs[i].value = "{self.solution}";
        inputs[i].dispatchEvent(new Event('change', {{ bubbles: true }}));
    }}
    
    // Способ 3: Ищем и нажимаем кнопку отправки
    var buttons = document.querySelectorAll('button[type="submit"], .submit-btn, .captcha-submit');
    if (buttons.length > 0) {{
        buttons[0].click();
        console.log("[INJECT] Clicked submit button");
        return true;
    }}
    
    // Способ 4: Поиск callback функции
    if (window.__captchaCallback) {{
        window.__captchaCallback("{self.solution}");
        console.log("[INJECT] Called __captchaCallback");
        return true;
    }}
    
    console.log("[INJECT] No injection method found");
    return false;
}})();
"""
        
        try:
            if self.script:
                result = self.script.call_sync("eval", inject_script)
                print(f"[+] Solution injected (result: {result})")
                return True
            else:
                print("[-] Script not loaded")
                return False
        except Exception as e:
            print(f"[-] Injection error: {e}")
            return False
    
    def run(self):
        """Главный цикл"""
        try:
            self.connect_device()
            self.load_hook()
            
            print("\n" + "="*60)
            print("[*] FRIDA WEBVIEW TOOL STARTED")
            print("[*] Waiting for events in app...")
            print("[*] Press Ctrl+C to stop")
            print("="*60 + "\n")
            
            while True:
                print("[*] Listening for captcha...")
                
                # Ждём обнаружения капчи (максимум 120 сек)
                if self.captcha_detected.wait(timeout=120):
                    if self.session_token:
                        print("\n[!!!] CAPTCHA DETECTED!")
                        
                        # Решаем капчу
                        if self.solve_captcha():
                            # Inject решение
                            time.sleep(1)
                            self.inject_solution()
                            print("[+] Waiting for success...")
                            time.sleep(3)
                        
                        # Reset для следующей капчи
                        self.session_token = None
                        self.solution = None
                        self.captcha_detected.clear()
                        
                        print("\n[*] Ready for next captcha\n")
                else:
                    print("[*] No captcha detected (timeout)")
                
                time.sleep(1)
        
        except KeyboardInterrupt:
            print("\n[*] Shutting down...")
        except Exception as e:
            print(f"[-] Fatal error: {e}")
            raise


if __name__ == "__main__":
    device_id = sys.argv[1] if len(sys.argv) > 1 else DEVICE_ID
    
    solver = FridaCaptchaSolver(device_id)
    solver.run()
