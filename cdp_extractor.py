"""
CDP Extractor - Извлечение session_token через Chrome DevTools Protocol
"""
import pychrome
import time
from typing import Optional, List, Any


class CDPExtractor:
    """Класс для извлечения данных из WebView через CDP"""
    
    def __init__(self, port: int = 9222):
        """
        Инициализация CDP экстрактора
        
        Args:
            port: Порт CDP (должен быть пробросан через ADB)
        """
        self.port = port
        self.browser: Any = None
        
    def connect(self):
        """Подключиться к Chrome DevTools"""
        try:
            self.browser = pychrome.Browser(url=f"http://127.0.0.1:{self.port}")
            print(f"Подключено к CDP на порту {self.port}")
        except Exception as e:
            raise Exception(f"Не удалось подключиться к CDP: {e}")
    
    def get_tabs(self) -> List:
        """
        Получить список открытых вкладок
        
        Returns:
            Список вкладок
        """
        if not self.browser:
            self.connect()
        
        try:
            tabs = self.browser.list_tab()  # type: ignore
            return tabs
        except Exception as e:
            print(f"Ошибка получения вкладок: {e}")
            return []
    
    def find_captcha_tab(self) -> Optional[object]:
        """
        Найти вкладку с капчей
        
        Returns:
            Объект вкладки с капчей или None
        """
        tabs = self.get_tabs()
        
        # Поиск по URL или title
        captcha_keywords = ['captcha', 'vk.com', 'oauth', 'api.vk.com']
        
        for tab in tabs:
            url = tab.url.lower() if hasattr(tab, 'url') else ''
            title = tab.title.lower() if hasattr(tab, 'title') else ''
            
            for keyword in captcha_keywords:
                if keyword in url or keyword in title:
                    print(f"Найдена вкладка с капчей: {tab.url}")
                    return tab
        
        # Если не нашли по ключевым словам, возвращаем первую вкладку
        if tabs:
            print(f"Капча не найдена явно, используем первую вкладку: {tabs[0].url}")
            return tabs[0]
        
        return None
    
    def extract_session_token(self) -> Optional[str]:
        """
        Извлечь session_token из капчи
        
        Returns:
            session_token или None
        """
        if not self.browser:
            self.connect()
        
        captcha_tab = self.find_captcha_tab()
        if not captcha_tab:
            print("Вкладка с капчей не найдена")
            return None
        
        tab: Optional[Any] = None
        try:
            tab = self._attach_tab(captcha_tab)
            if tab is None:
                return None
            self._prepare_tab(tab)
            
            # Список путей для поиска токена
            token_paths = [
                "window.init.data.session_token",
                "window.captchaData.session_token",
                "window.__CAPTCHA_DATA__.session_token",
                "window.VK && window.VK.captcha && window.VK.captcha.session_token",
            ]
            
            token = None
            
            # Попытка извлечения из основного контекста
            for path in token_paths:
                try:
                    result = tab.Runtime.evaluate(expression=path)
                    value = result.get('result', {}).get('value')
                    
                    if value and value != 'undefined':
                        token = value
                        print(f"Токен найден через: {path}")
                        break
                except Exception:
                    continue
            
            # Если не нашли, пробуем через iframe
            if not token:
                token = self._extract_from_iframe(tab)
            
            return token
            
        except Exception as e:
            print(f"Ошибка извлечения токена: {e}")
            return None
        finally:
            if tab is not None:
                try:
                    tab.stop()
                except Exception:
                    pass
    
    def _extract_from_iframe(self, tab) -> Optional[str]:
        """
        Извлечь токен из iframe
        
        Args:
            tab: Объект вкладки
            
        Returns:
            session_token или None
        """
        try:
            # Получаем список фреймов
            frames_result = tab.Page.getFrameTree()
            child_frames = frames_result.get('frameTree', {}).get('childFrames', [])
            
            # Проверяем каждый iframe
            for frame_info in child_frames:
                frame_id = frame_info.get('frame', {}).get('id')
                
                if frame_id:
                    try:
                        # Пытаемся выполнить JS в контексте iframe
                        result = tab.Runtime.evaluate(
                            expression="window.init && window.init.data && window.init.data.session_token",
                            contextId=frame_id
                        )
                        
                        value = result.get('result', {}).get('value')
                        if value and value != 'undefined':
                            print(f"Токен найден в iframe: {frame_id}")
                            return value
                    except Exception:
                        continue
            
            # Альтернативный метод: переключение контекста в iframe
            try:
                iframe_switch_code = """
                (function() {
                    var iframe = document.querySelector('iframe');
                    if (iframe && iframe.contentWindow) {
                        try {
                            return iframe.contentWindow.init.data.session_token;
                        } catch(e) {
                            return null;
                        }
                    }
                    return null;
                })()
                """
                
                result = tab.Runtime.evaluate(expression=iframe_switch_code)
                value = result.get('result', {}).get('value')
                
                if value:
                    print("Токен найден через переключение в iframe")
                    return value
            except Exception:
                pass
                
        except Exception as e:
            print(f"Ошибка извлечения из iframe: {e}")
        
        return None
    
    def get_page_html(self) -> Optional[str]:
        """
        Получить HTML текущей страницы (для отладки)
        
        Returns:
            HTML страницы или None
        """
        if not self.browser:
            self.connect()
        
        captcha_tab = self.find_captcha_tab()
        if not captcha_tab:
            return None
        
        tab: Optional[Any] = None
        try:
            tab = self._attach_tab(captcha_tab)
            if tab is None:
                return None
            self._prepare_tab(tab)
            
            result = tab.Runtime.evaluate(expression="document.documentElement.outerHTML")
            html = result.get('result', {}).get('value', '')
            
            return html
        except Exception as e:
            print(f"Ошибка получения HTML: {e}")
            return None
        finally:
            if tab is not None:
                try:
                    tab.stop()
                except Exception:
                    pass

    def _attach_tab(self, tab_info: Any) -> Any:
        """Подключиться к существующей вкладке"""
        if self.browser is not None and hasattr(self.browser, "connect_tab"):
            try:
                return self.browser.connect_tab(tab_id=tab_info.id)  # type: ignore
            except Exception:
                pass
        return tab_info

    def _prepare_tab(self, tab: Any):
        """Подготовить вкладку для вызовов Runtime/Page"""
        tab.start()
        # Ждем, пока CDP сессия станет доступной
        for _ in range(10):
            try:
                tab.Runtime.enable()
                break
            except Exception:
                time.sleep(0.1)
        try:
            tab.Page.enable()
        except Exception:
            pass


if __name__ == "__main__":
    # Тестирование
    print("CDP Extractor Test")
    print("Убедитесь, что порт пробросан через ADB:")
    print("  adb forward tcp:9222 localabstract:chrome_devtools_remote")
    print()
    
    extractor = CDPExtractor(port=9222)
    
    try:
        extractor.connect()
        tabs = extractor.get_tabs()
        print(f"Найдено вкладок: {len(tabs)}")
        
        for i, tab in enumerate(tabs):
            print(f"  {i+1}. {tab.url}")
        
        print("\nПопытка извлечения session_token...")
        token = extractor.extract_session_token()
        
        if token:
            print(f"✓ Токен получен: {token[:30]}..." if len(token) > 30 else f"✓ Токен получен: {token}")
        else:
            print("✗ Токен не найден")
            
    except Exception as e:
        print(f"Ошибка: {e}")
