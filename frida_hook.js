// Frida hook для перехвата VK Captcha
// Загружается в процесс com.vkontakte.android

console.log("[*] Frida hook loaded");

// Перехватываем постMessage и J2V вызовы (WebView <-> JavaScript Bridge)
if (typeof window !== 'undefined') {
    
    // Способ 1: Перехватить vkBridge (если есть)
    if (window.vkBridge) {
        console.log("[+] vkBridge detected");
        
        var originalSend = window.vkBridge.send;
        window.vkBridge.send = function(method, params, callback) {
            console.log("[BRIDGE]", method, JSON.stringify(params));
            
            // Если это решение капчи, логируем всё
            if (method && (
                method.includes("Captcha") || 
                method.includes("captcha") ||
                (params && (params.captcha_key || params.session_token))
            )) {
                console.log("[!!!CAPTCHA_SOLVE!!!]", JSON.stringify({
                    method: method,
                    params: params
                }));
            }
            
            return originalSend.call(this, method, params, callback);
        };
    }
    
    // Способ 2: Перехватить fetch для VK API запросов
    if (typeof fetch !== 'undefined') {
        var originalFetch = window.fetch;
        window.fetch = function(...args) {
            var url = args[0];
            if (typeof url === 'string' && (url.includes('/api/') || url.includes('captcha'))) {
                console.log("[FETCH]", url, args[1] ? args[1].body : '');
            }
            return originalFetch.apply(this, args);
        };
    }
    
    // Способ 3: Перехватить XMLHttpRequest
    if (typeof XMLHttpRequest !== 'undefined') {
        var XHRPrototype = XMLHttpRequest.prototype;
        var originalOpen = XHRPrototype.open;
        var originalSend = XHRPrototype.send;
        
        XHRPrototype.open = function(method, url) {
            this._url = url;
            return originalOpen.apply(this, arguments);
        };
        
        XHRPrototype.send = function(body) {
            if (this._url && (this._url.includes('captcha') || this._url.includes('/api/'))) {
                console.log("[XHR]", this._url, body);
            }
            return originalSend.apply(this, arguments);
        };
    }
    
    // Способ 4: Перехватить localStorage (может быть session_token)
    if (typeof Storage !== 'undefined') {
        var originalSetItem = Storage.prototype.setItem;
        Storage.prototype.setItem = function(key, value) {
            if (key.includes('session') || key.includes('token') || key.includes('captcha')) {
                console.log("[STORAGE]", key, value);
            }
            return originalSetItem.call(this, key, value);
        };
    }
}

console.log("[*] All hooks installed, waiting for captcha...");
