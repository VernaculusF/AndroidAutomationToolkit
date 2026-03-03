"""
VK Captcha Auto Solver - Главный скрипт
Автоматическое решение VK капчи (слайдер-пазл) на Android устройстве
"""
import time
import json
import sys
import os

from adb_controller import ADBController
from cdp_extractor import CDPExtractor
from captcha_solver import CaptchaSolver
from captcha_detector import CaptchaDetector, SliderHandler


class VKCaptchaAutoSolver:
    """Главный класс автоматического решения VK капчи"""
    
    def __init__(self, config_path: str = "config.json"):
        """
        Инициализация
        
        Args:
            config_path: Путь к файлу конфигурации
        """
        self.config = self._load_config(config_path)
        
        # Инициализация компонентов
        self.adb = ADBController(
            device_id=self.config.get('adb_device'),
            adb_path=self.config.get('adb_path')
        )
        self.cdp = CDPExtractor(port=self.config.get('cdp_port', 9222))
        self.solver = CaptchaSolver(api_key=self.config['api_key'])
        self.detector = CaptchaDetector(
            tesseract_path=self.config.get('tesseract_path')
        )
        self.slider_handler = SliderHandler(self.adb)
        
        self.debug = self.config.get('debug', False)
        self.check_interval = self.config.get('check_interval', 1)
        self.use_color_detection = self.config.get('use_color_detection', False)
        
    def _load_config(self, config_path: str) -> dict:
        """Загрузить конфигурацию из JSON"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            if not config.get('api_key') or config['api_key'] == 'YOUR_2CAPTCHA_API_KEY':
                raise ValueError("API ключ 2captcha не настроен в config.json")
            
            return config
        except FileNotFoundError:
            print(f"⚠ Файл конфигурации не найден: {config_path}")
            print("Создайте config.json на основе config.example.json")
            sys.exit(1)
        except json.JSONDecodeError as e:
            print(f"✗ Ошибка парсинга JSON: {e}")
            sys.exit(1)
    
    def setup(self):
        """Первоначальная настройка"""
        print("=" * 60)
        print("VK Captcha Auto Solver - Настройка")
        print("=" * 60)
        
        # Проверка устройств
        print("\n1. Проверка ADB устройств...")
        devices = self.adb.get_devices()
        
        if not devices:
            print("✗ Устройства не найдены!")
            print("  Подключите Android устройство и включите USB-отладку")
            return False
        
        print(f"✓ Найдено устройств: {len(devices)}")
        for i, device in enumerate(devices):
            print(f"  {i+1}. {device}")
        
        # Проверка баланса 2captcha
        print("\n2. Проверка баланса 2captcha...")
        balance = self.solver.get_balance()
        
        if balance is None:
            print("✗ Не удалось получить баланс")
            print("  Проверьте API ключ в config.json")
            return False
        
        print(f"✓ Баланс: ${balance:.2f}")
        
        if balance < 0.01:
            print("⚠ Недостаточно средств на балансе!")
            return False
        
        # Настройка CDP
        print("\n3. Настройка Chrome DevTools Protocol...")
        print(f"  Пробрасываем порт {self.config.get('cdp_port', 9222)}...")
        
        try:
            self.adb.forward_port(
                self.config.get('cdp_port', 9222),
                'chrome_devtools_remote'
            )
            print("✓ Порт пробросан")
            
            # Проверка подключения
            time.sleep(1)
            self.cdp.connect()
            tabs = self.cdp.get_tabs()
            print(f"✓ CDP подключен, найдено вкладок: {len(tabs)}")
            
        except Exception as e:
            print(f"✗ Ошибка настройки CDP: {e}")
            print("\nУбедитесь что:")
            print("  1. Chrome открыт на Android устройстве")
            print("  2. В Chrome включен remote debugging:")
            print("     chrome://inspect/#devices")
            return False
        
        print("\n" + "=" * 60)
        print("✓ Настройка завершена успешно!")
        print("=" * 60)
        
        return True
    
    def run(self):
        """Главный цикл работы"""
        print("\n🔄 Запуск мониторинга капчи...")
        print("Нажмите Ctrl+C для остановки\n")
        
        consecutive_errors = 0
        max_consecutive_errors = 5
        
        try:
            while True:
                try:
                    # 1. Скриншот и проверка наличия капчи
                    screenshot = self.adb.screenshot()
                    
                    is_captcha = self.detector.detect_vk_captcha(screenshot)
                    
                    if not is_captcha and self.use_color_detection:
                        # Дополнительная проверка по цвету (опционально)
                        is_captcha = self.detector.detect_by_color(screenshot)
                    
                    if not is_captcha:
                        if self.debug:
                            print(".", end="", flush=True)
                        time.sleep(self.check_interval)
                        consecutive_errors = 0
                        continue
                    
                    print(f"\n[{self._timestamp()}] 🎯 VK Captcha обнаружена!")
                    
                    # Сохраняем скриншот для отладки
                    if self.debug:
                        os.makedirs('screenshots', exist_ok=True)
                        with open(f'screenshots/captcha_{int(time.time())}.png', 'wb') as f:
                            f.write(screenshot)
                    
                    # 2. Извлечение session_token
                    print(f"[{self._timestamp()}] 🔍 Извлечение session_token...")
                    token = self.cdp.extract_session_token()
                    
                    if not token:
                        print(f"[{self._timestamp()}] ✗ Не удалось извлечь session_token")
                        print("  Пропуск. Попробуем в следующий раз...")
                        time.sleep(5)
                        continue
                    
                    if self.debug:
                        print(f"  Token: {token[:30]}...")
                    else:
                        print(f"[{self._timestamp()}] ✓ session_token получен")
                    
                    # 3. Отправка в 2captcha
                    print(f"[{self._timestamp()}] 📤 Отправка в 2captcha...")
                    solution = self.solver.solve_vk_captcha(token)
                    
                    if not solution:
                        print(f"[{self._timestamp()}] ✗ Капча не решена")
                        time.sleep(5)
                        continue
                    
                    print(f"[{self._timestamp()}] ✓ Решение получено: {solution}")
                    
                    # 4. Эмуляция свайпа
                    print(f"[{self._timestamp()}] 🖱️  Применение решения...")
                    success = self.slider_handler.apply_slider_solution(solution)
                    
                    if success:
                        print(f"[{self._timestamp()}] ✓ Свайп выполнен!")
                        print(f"[{self._timestamp()}] ⏸️  Пауза 5 сек...\n")
                        time.sleep(5)
                    else:
                        print(f"[{self._timestamp()}] ✗ Ошибка выполнения свайпа")
                    
                    consecutive_errors = 0
                    
                except KeyboardInterrupt:
                    raise
                except Exception as e:
                    consecutive_errors += 1
                    print(f"\n[{self._timestamp()}] ✗ Ошибка: {e}")
                    
                    if consecutive_errors >= max_consecutive_errors:
                        print(f"\n⚠ Слишком много ошибок ({consecutive_errors}). Остановка.")
                        break
                    
                    print(f"  Попытка {consecutive_errors}/{max_consecutive_errors}")
                    time.sleep(3)
        
        except KeyboardInterrupt:
            print("\n\n⏹️  Остановка по запросу пользователя")
        
        print("\n" + "=" * 60)
        print("Работа завершена")
        print("=" * 60)
    
    def _timestamp(self) -> str:
        """Получить текущее время для логов"""
        return time.strftime("%H:%M:%S")


def main():
    """Точка входа"""
    print("""
╔══════════════════════════════════════════════════════════╗
║        VK Captcha Auto Solver v1.0                       ║
║        Автоматическое решение VK капчи                   ║
╚══════════════════════════════════════════════════════════╝
    """)
    
    # Проверка config.json
    if not os.path.exists('config.json'):
        print("⚠ config.json не найден!")
        print("\nСоздайте config.json на основе config.example.json:")
        print("  1. Скопируйте config.example.json -> config.json")
        print("  2. Укажите ваш API ключ от 2captcha")
        print("  3. Запустите скрипт снова")
        sys.exit(1)
    
    # Инициализация и запуск
    try:
        solver = VKCaptchaAutoSolver()
        
        # Настройка
        if not solver.setup():
            print("\n✗ Настройка не завершена. Исправьте ошибки и запустите снова.")
            sys.exit(1)
        
        # Запуск главного цикла
        solver.run()
        
    except Exception as e:
        print(f"\n✗ Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
