"""
Captcha Detector & Slider Handler - Детектор капчи и управление слайдером
"""
import cv2
import numpy as np
import pytesseract
import xml.etree.ElementTree as ET
import re
from typing import Optional, Dict
from io import BytesIO
from PIL import Image


class CaptchaDetector:
    """Класс для обнаружения VK капчи на скриншоте"""
    
    def __init__(self, tesseract_path: Optional[str] = None):
        """Инициализация детектора"""
        if tesseract_path:
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
        # Ключевые слова для поиска капчи
        self.keywords = [
            'соберите', 'слова', 'фрагменты', 'ползунок',
            'captcha', 'капча', 'проверка', 'puzzle'
        ]
    
    def detect_vk_captcha(self, screenshot_bytes: bytes) -> bool:
        """
        Обнаружить VK капчу на скриншоте
        
        Args:
            screenshot_bytes: Скриншот в байтах (PNG)
            
        Returns:
            True если капча обнаружена
        """
        try:
            # Конвертируем в PIL Image
            image = Image.open(BytesIO(screenshot_bytes))
            
            # OCR распознавание текста
            text = pytesseract.image_to_string(image, lang='rus+eng').lower()
            
            # Поиск ключевых слов
            for keyword in self.keywords:
                if keyword in text:
                    print(f"Капча обнаружена по ключевому слову: '{keyword}'")
                    return True
            
            return False
            
        except Exception as e:
            print(f"Ошибка детектора: {e}")
            return False
    
    def detect_by_color(self, screenshot_bytes: bytes) -> bool:
        """
        Детектор по цветовым особенностям VK капчи (дополнительный метод)
        
        Args:
            screenshot_bytes: Скриншот в байтах
            
        Returns:
            True если похоже на капчу
        """
        try:
            # Конвертируем в numpy array
            nparr = np.frombuffer(screenshot_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if img is None:
                return False
            
            # VK капча обычно имеет характерные синие тона
            hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
            
            # Диапазон синего цвета VK
            lower_blue = np.array([100, 50, 50])
            upper_blue = np.array([130, 255, 255])
            
            mask = cv2.inRange(hsv, lower_blue, upper_blue)
            blue_pixels = cv2.countNonZero(mask)
            total_pixels = img.shape[0] * img.shape[1]
            
            blue_ratio = blue_pixels / total_pixels
            
            # Если более 5% пикселей синие - возможно капча
            if blue_ratio > 0.05:
                print(f"Обнаружено {blue_ratio*100:.1f}% синих пикселей (VK цвет)")
                return True
            
            return False
            
        except Exception as e:
            print(f"Ошибка цветового детектора: {e}")
            return False


class SliderHandler:
    """Класс для работы со слайдером капчи"""
    
    def __init__(self, adb_controller):
        """
        Инициализация обработчика слайдера
        
        Args:
            adb_controller: Экземпляр ADBController
        """
        self.adb = adb_controller
    
    def find_slider_in_xml(self, xml_data: str) -> Optional[Dict[str, int]]:
        """
        Найти координаты слайдера в XML дампе
        
        Args:
            xml_data: XML строка от uiautomator
            
        Returns:
            Словарь с координатами {'x': int, 'y': int} или None
        """
        try:
            root = ET.fromstring(xml_data)
            
            # Варианты классов слайдера
            slider_classes = [
                "android.widget.SeekBar",
                "android.widget.Slider",
                "androidx.appcompat.widget.AppCompatSeekBar",
                "android.webkit.WebView"  # Иногда слайдер внутри WebView
            ]
            
            slider = None
            for cls in slider_classes:
                slider = root.find(f".//node[@class='{cls}']")
                if slider:
                    print(f"Слайдер найден: {cls}")
                    break
            
            if not slider:
                # Поиск по resource-id или text
                slider = root.find(".//node[contains(@resource-id, 'slider')]")
                if slider:
                    print("Слайдер найден по resource-id")
            
            if slider:
                bounds = slider.get('bounds')  # Формат: [x1,y1][x2,y2]
                
                if bounds:
                    coords = self._parse_bounds(bounds)
                    if coords:
                        return coords
            
            # Если точный слайдер не найден, ищем WebView (капча может быть внутри)
            webview = root.find(".//node[@class='android.webkit.WebView']")
            if webview:
                bounds = webview.get('bounds')
                if bounds:
                    coords = self._parse_bounds(bounds)
                    if coords:
                        print("Используем координаты WebView (слайдер внутри)")
                        # Смещаем Y к нижней части, где обычно слайдер
                        coords['y'] = int(coords['y'] + (coords.get('height', 100) * 0.8))
                        return coords
            
            return None
            
        except Exception as e:
            print(f"Ошибка парсинга XML: {e}")
            return None
    
    def _parse_bounds(self, bounds: str) -> Optional[Dict[str, int]]:
        """
        Распарсить строку bounds
        
        Args:
            bounds: Строка вида "[x1,y1][x2,y2]"
            
        Returns:
            Словарь с координатами
        """
        try:
            match = re.findall(r'\[(\d+),(\d+)\]', bounds)
            
            if match and len(match) == 2:
                x1, y1 = int(match[0][0]), int(match[0][1])
                x2, y2 = int(match[1][0]), int(match[1][1])
                
                # Вычисляем начало слайдера и центр по Y
                x_start = x1 + 10  # Небольшой отступ от края
                y_center = (y1 + y2) // 2
                
                width = x2 - x1
                height = y2 - y1
                
                return {
                    'x': x_start,
                    'y': y_center,
                    'width': width,
                    'height': height
                }
        except Exception as e:
            print(f"Ошибка парсинга bounds: {e}")
        
        return None
    
    def apply_slider_solution(self, solution: str) -> bool:
        """
        Применить решение слайдера
        
        Args:
            solution: Смещение в пикселях (строка или число)
            
        Returns:
            True если успешно
        """
        try:
            # Получаем координаты слайдера
            xml_data = self.adb.xml_dump()
            slider = self.find_slider_in_xml(xml_data)
            
            if not slider:
                print("⚠ Слайдер не найден в UI")
                # Используем примерные координаты (для тестирования)
                print("Используем примерные координаты слайдера")
                slider = {'x': 100, 'y': 800, 'width': 600}
            
            # Парсим решение
            offset = int(solution) if isinstance(solution, str) else solution
            
            # Координаты свайпа
            x_start = slider['x']
            y = slider['y']
            x_end = x_start + offset
            
            # Ограничиваем в пределах ширины слайдера
            max_x = slider['x'] + slider.get('width', 500)
            x_end = min(x_end, max_x)
            
            print(f"Выполняется свайп: ({x_start}, {y}) → ({x_end}, {y})")
            
            # Выполняем свайп с естественной скоростью
            self.adb.swipe(x_start, y, x_end, y, duration=600)
            
            return True
            
        except Exception as e:
            print(f"Ошибка применения решения: {e}")
            return False


if __name__ == "__main__":
    # Тестирование детектора
    print("Captcha Detector & Slider Handler Test")
    
    from adb_controller import ADBController
    
    adb = ADBController()
    
    # Тест детектора
    detector = CaptchaDetector()
    screenshot = adb.screenshot()
    
    print("\n1. Проверка детектора OCR...")
    is_captcha = detector.detect_vk_captcha(screenshot)
    print(f"Капча обнаружена (OCR): {is_captcha}")
    
    print("\n2. Проверка детектора по цвету...")
    is_captcha_color = detector.detect_by_color(screenshot)
    print(f"Капча обнаружена (цвет): {is_captcha_color}")
    
    # Тест слайдера
    print("\n3. Поиск слайдера...")
    handler = SliderHandler(adb)
    xml_data = adb.xml_dump()
    slider = handler.find_slider_in_xml(xml_data)
    
    if slider:
        print(f"Слайдер найден: x={slider['x']}, y={slider['y']}, width={slider.get('width', 'N/A')}")
    else:
        print("Слайдер не найден")
