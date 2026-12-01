"""Сохраняет docs/screenshot_bot.png из docs/bot_preview.html через Qt WebEngine.

Требует: pip install PySide6-WebEngine
Запуск: py -3 scripts/capture_bot_screenshot.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
HTML = DOCS / "bot_preview.html"
OUTPUT = DOCS / "bot_mockup.png"   # мокап; живой скрин — docs/screenshot_bot.jpg


def main() -> int:
    if not HTML.exists():
        print("Сначала запустите: py -3 scripts/generate_portfolio_assets.py")
        return 1

    try:
        from PySide6.QtCore import QTimer, QUrl
        from PySide6.QtWebEngineWidgets import QWebEngineView
        from PySide6.QtWidgets import QApplication
    except ImportError:
        print("Установите: pip install PySide6-WebEngine")
        print("Или откройте docs/bot_preview.html в браузере и сделайте скриншот вручную.")
        return 1

    app = QApplication(sys.argv)
    view = QWebEngineView()
    view.resize(480, 720)
    view.setFixedSize(480, 720)
    view.load(QUrl.fromLocalFile(str(HTML.resolve())))

    saved = {"ok": False}

    def capture() -> None:
        pixmap = view.grab()
        DOCS.mkdir(parents=True, exist_ok=True)
        if pixmap.save(str(OUTPUT)):
            print(f"Сохранено: {OUTPUT}")
            saved["ok"] = True
        else:
            print("Не удалось сохранить PNG.")
        app.quit()

    def on_load(ok: bool) -> None:
        if not ok:
            print("Не удалось загрузить HTML.")
            app.quit()
            return
        view.show()
        app.processEvents()
        QTimer.singleShot(800, capture)

    view.loadFinished.connect(on_load)
    exit_code = app.exec()
    return 0 if saved["ok"] else exit_code


if __name__ == "__main__":
    raise SystemExit(main())
