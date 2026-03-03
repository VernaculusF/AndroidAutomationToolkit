"""
Captcha Solver - Интеграция с 2captcha для решения VK Captcha
"""
import requests
import time
from typing import Optional, Dict


class CaptchaSolver:
    """Класс для решения капчи через 2captcha API"""
    
    def __init__(self, api_key: str):
        """
        Инициализация solver
        
        Args:
            api_key: API ключ от 2captcha
        """
        self.api_key = api_key
        self.create_task_url = "https://api.2captcha.com/createTask"
        self.get_result_url = "https://api.2captcha.com/getTaskResult"
        
    def solve_vk_captcha(self, session_token: str, proxy: Optional[Dict] = None) -> Optional[str]:
        """
        Решить VK капчу
        
        Args:
            session_token: session_token из WebView
            proxy: Прокси (опционально) {"type": "http", "address": "1.2.3.4", "port": 8080, ...}
            
        Returns:
            Решение (смещение слайдера в пикселях) или None
        """
        # Определяем тип задачи
        if proxy:
            task_type = "VkCaptchaTask"
        else:
            task_type = "VkCaptchaTaskProxyless"
        
        # Создаем задачу
        task_id = self._create_task(session_token, task_type, proxy)
        
        if not task_id:
            return None
        
        # Ждем результат
        result = self._wait_for_result(task_id)
        
        return result
    
    def _create_task(self, session_token: str, task_type: str, proxy: Optional[Dict] = None) -> Optional[int]:
        """
        Создать задачу в 2captcha
        
        Args:
            session_token: Токен из капчи
            task_type: Тип задачи (VkCaptchaTask или VkCaptchaTaskProxyless)
            proxy: Данные прокси
            
        Returns:
            ID задачи или None
        """
        payload = {
            "clientKey": self.api_key,
            "task": {
                "type": task_type,
                "websiteKey": session_token
            }
        }
        
        # Добавляем прокси если нужно
        if proxy and task_type == "VkCaptchaTask":
            payload["task"]["proxyType"] = proxy.get("type", "http")
            payload["task"]["proxyAddress"] = proxy["address"]
            payload["task"]["proxyPort"] = proxy["port"]
            
            if "login" in proxy:
                payload["task"]["proxyLogin"] = proxy["login"]
            if "password" in proxy:
                payload["task"]["proxyPassword"] = proxy["password"]
        
        try:
            response = requests.post(self.create_task_url, json=payload, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get('errorId') == 0:
                task_id = data.get('taskId')
                print(f"Задача создана: {task_id}")
                return task_id
            else:
                error_code = data.get('errorCode', 'UNKNOWN')
                error_desc = data.get('errorDescription', 'Неизвестная ошибка')
                print(f"Ошибка создания задачи: {error_code} - {error_desc}")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"Ошибка запроса к 2captcha: {e}")
            return None
    
    def _wait_for_result(self, task_id: int, max_attempts: int = 30, interval: int = 5) -> Optional[str]:
        """
        Ожидание результата решения капчи
        
        Args:
            task_id: ID задачи
            max_attempts: Максимальное количество попыток
            interval: Интервал между попытками в секундах
            
        Returns:
            Решение капчи или None
        """
        payload = {
            "clientKey": self.api_key,
            "taskId": task_id
        }
        
        for attempt in range(max_attempts):
            time.sleep(interval)
            
            try:
                response = requests.post(self.get_result_url, json=payload, timeout=30)
                response.raise_for_status()
                
                data = response.json()
                
                if data.get('errorId') != 0:
                    error_code = data.get('errorCode', 'UNKNOWN')
                    error_desc = data.get('errorDescription', 'Неизвестная ошибка')
                    print(f"Ошибка получения результата: {error_code} - {error_desc}")
                    return None
                
                status = data.get('status')
                
                if status == 'processing':
                    print(f"Ожидание решения... ({attempt + 1}/{max_attempts})")
                    continue
                
                if status == 'ready':
                    solution = data.get('solution', {}).get('answer')
                    if solution:
                        print(f"✓ Капча решена: {solution}")
                        return solution
                    else:
                        print("Решение получено, но пустое")
                        return None
                
            except requests.exceptions.RequestException as e:
                print(f"Ошибка запроса результата: {e}")
                continue
        
        print("Превышено время ожидания решения капчи")
        return None
    
    def get_balance(self) -> Optional[float]:
        """
        Получить баланс аккаунта 2captcha
        
        Returns:
            Баланс в USD или None
        """
        payload = {
            "clientKey": self.api_key
        }
        
        try:
            response = requests.post(
                "https://api.2captcha.com/getBalance", 
                json=payload, 
                timeout=10
            )
            response.raise_for_status()
            
            data = response.json()
            
            if data.get('errorId') == 0:
                balance = data.get('balance', 0)
                return balance
            else:
                print(f"Ошибка получения баланса: {data.get('errorDescription')}")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"Ошибка запроса баланса: {e}")
            return None


if __name__ == "__main__":
    # Тестирование
    import sys
    
    if len(sys.argv) < 2:
        print("Использование: python captcha_solver.py <API_KEY>")
        sys.exit(1)
    
    api_key = sys.argv[1]
    solver = CaptchaSolver(api_key)
    
    # Проверяем баланс
    print("Проверка баланса...")
    balance = solver.get_balance()
    
    if balance is not None:
        print(f"Баланс: ${balance:.2f}")
        
        if balance < 0.01:
            print("⚠ Недостаточно средств на балансе")
    else:
        print("✗ Не удалось получить баланс")
    
    # Тест решения (требуется реальный session_token)
    # test_token = "test_session_token_here"
    # result = solver.solve_vk_captcha(test_token)
    # print(f"Результат: {result}")
