"""
ADB Controller - Управление Android устройством через ADB
"""
import os
import subprocess
import time
from typing import Optional


class ADBController:
    """Класс для управления Android устройством через ADB"""
    
    def __init__(self, device_id: Optional[str] = None, adb_path: Optional[str] = None):
        """
        Инициализация контроллера
        
        Args:
            device_id: ID устройства (если None, будет использовано первое доступное)
            adb_path: Путь к adb.exe (если None, используется adb из PATH)
        """
        self.device_id = device_id
        self.adb_path = adb_path or "adb"
        self._check_adb()
        
    def _check_adb(self):
        """Проверка наличия ADB"""
        try:
            result = subprocess.run([self.adb_path, 'version'], 
                                  capture_output=True, 
                                  text=True, 
                                  timeout=5)
            if result.returncode != 0:
                raise Exception("ADB не найден")
            print(f"ADB версия: {result.stdout.split()[4]}")
        except FileNotFoundError:
            if self.adb_path == "adb":
                fallback_path = r"C:\platform-tools\adb.exe"
                if os.path.exists(fallback_path):
                    self.adb_path = fallback_path
                    return self._check_adb()
            raise Exception("ADB не установлен. Установите Android SDK Platform Tools")
        except Exception as e:
            raise Exception(f"Ошибка проверки ADB: {e}")
    
    def _run_command(self, command: list, timeout: int = 10) -> subprocess.CompletedProcess:
        """
        Выполнение ADB команды
        
        Args:
            command: Список аргументов команды
            timeout: Таймаут выполнения
            
        Returns:
            Результат выполнения команды
        """
        if self.device_id:
            cmd = [self.adb_path, '-s', self.device_id] + command
        else:
            cmd = [self.adb_path] + command
            
        return subprocess.run(cmd, 
                            capture_output=True, 
                            timeout=timeout)
    
    def get_devices(self) -> list:
        """
        Получить список подключенных устройств
        
        Returns:
            Список ID устройств
        """
        result = self._run_command(['devices'])
        lines = result.stdout.decode('utf-8').strip().split('\n')[1:]
        devices = [line.split('\t')[0] for line in lines if '\tdevice' in line]
        return devices
    
    def screenshot(self) -> bytes:
        """
        Сделать скриншот экрана
        
        Returns:
            PNG изображение в байтах
        """
        result = self._run_command(['exec-out', 'screencap', '-p'], timeout=15)
        if result.returncode != 0:
            raise Exception(f"Ошибка скриншота: {result.stderr.decode('utf-8')}")
        return result.stdout
    
    def tap(self, x: int, y: int):
        """
        Тап по координатам
        
        Args:
            x: Координата X
            y: Координата Y
        """
        result = self._run_command(['shell', 'input', 'tap', str(x), str(y)])
        if result.returncode != 0:
            raise Exception(f"Ошибка тапа: {result.stderr.decode('utf-8')}")
        time.sleep(0.1)
    
    def swipe(self, x1: int, y1: int, x2: int, y2: int, duration: int = 500):
        """
        Свайп от точки к точке
        
        Args:
            x1, y1: Начальные координаты
            x2, y2: Конечные координаты
            duration: Длительность в миллисекундах
        """
        result = self._run_command([
            'shell', 'input', 'swipe', 
            str(x1), str(y1), str(x2), str(y2), str(duration)
        ])
        if result.returncode != 0:
            raise Exception(f"Ошибка свайпа: {result.stderr.decode('utf-8')}")
        time.sleep(0.1)
    
    def xml_dump(self) -> str:
        """
        Получить XML дамп UI иерархии
        
        Returns:
            XML строка
        """
        result = self._run_command(['exec-out', 'uiautomator', 'dump', '/dev/tty'], 
                                   timeout=15)
        if result.returncode != 0:
            raise Exception(f"Ошибка XML dump: {result.stderr.decode('utf-8')}")
        
        xml_data = result.stdout.decode('utf-8')
        # Убираем служебные сообщения uiautomator
        if 'UI hierchary dumped to:' in xml_data or 'UI hierarchy dumped to:' in xml_data:
            xml_data = xml_data.split('<?xml', 1)[1]
            xml_data = '<?xml' + xml_data
        
        return xml_data
    
    def forward_port(self, local_port: int, remote_abstract: str):
        """
        Пробросить порт для CDP подключения
        
        Args:
            local_port: Локальный порт (например, 9222)
            remote_abstract: Удаленный abstract socket (например, 'chrome_devtools_remote')
        """
        result = self._run_command([
            'forward', 
            f'tcp:{local_port}', 
            f'localabstract:{remote_abstract}'
        ])
        if result.returncode != 0:
            raise Exception(f"Ошибка проброса порта: {result.stderr.decode('utf-8')}")
        print(f"Порт {local_port} пробрасывается на {remote_abstract}")
    
    def input_text(self, text: str):
        """
        Ввод текста в активное поле
        
        Args:
            text: Текст для ввода
        """
        # Экранируем специальные символы
        text = text.replace(' ', '%s')
        result = self._run_command(['shell', 'input', 'text', text])
        if result.returncode != 0:
            raise Exception(f"Ошибка ввода текста: {result.stderr.decode('utf-8')}")
        time.sleep(0.1)


if __name__ == "__main__":
    # Тестирование
    adb = ADBController()
    devices = adb.get_devices()
    print(f"Подключенные устройства: {devices}")
    
    if devices:
        print("Делаем скриншот...")
        screenshot = adb.screenshot()
        print(f"Размер скриншота: {len(screenshot)} байт")
        
        # Сохраняем для проверки
        with open('test_screenshot.png', 'wb') as f:
            f.write(screenshot)
        print("Скриншот сохранен в test_screenshot.png")
