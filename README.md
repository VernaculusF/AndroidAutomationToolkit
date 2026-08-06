# Android Automation Toolkit

A collection of Python and JavaScript tools for controlling Android devices through ADB and instrumenting applications with Frida. The repository also includes clients that submit CAPTCHA tasks to an external recognition service.

## Features

- `adb_controller.py` captures screenshots, performs taps and gestures, and exports the UI hierarchy through ADB.
- `frida_hook.js` intercepts WebView events and data in an Android application process.
- `frida_captcha_solver.py` loads the Frida hook and sends captured data to an external recognition API.
- `captcha_solver.py` creates 2Captcha tasks and polls the API for results.
- `test_captcha.py` provides a sample CAPTCHA-processing workflow.
- `vk_web_solver/` contains a separate experimental browser-based solver.

## Stack

- Python 3
- JavaScript
- Android Debug Bridge
- Frida
- Requests
- OpenCV, Pillow, and Tesseract

## Quick start

Install Android SDK Platform Tools, Python, and the project dependencies:

```bash
git clone https://github.com/VernaculusF/AndroidAutomationToolkit.git
cd AndroidAutomationToolkit
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp config.example.json config.json
adb devices
python adb_controller.py
```

Frida workflows require the corresponding Python packages and a compatible `frida-server` on the test device. Do not commit API keys, proxies, or the local `config.json` file.

Use these tools only on devices and applications that you are authorized to test. Compatibility depends on the Android, application, Frida, and external API versions.

## Project structure

```text
adb_controller.py         ADB device control
captcha_solver.py         External recognition API client
frida_captcha_solver.py   Frida client and event processing
frida_hook.js             WebView JavaScript hooks
test_captcha.py           Example workflow
config.example.json       Configuration template
vk_web_solver/            Experimental browser-based solver
```

## License

MIT
