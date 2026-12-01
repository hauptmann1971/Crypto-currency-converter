"""Генерация скриншотов и превью для портфолио (Kwork / GitHub).

Запуск из корня проекта:
    py -3 scripts/generate_portfolio_assets.py
"""

from __future__ import annotations

import subprocess
import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DESKTOP_SHOT = DOCS / "screenshot_desktop.png"
BOT_PREVIEW_HTML = DOCS / "bot_preview.html"
# ВНИМАНИЕ: это мокап, а не реальный скриншот. Живой скрин лежит в docs/screenshot_bot.jpg
# и делается с телефона. Сюда пишем отдельное имя, чтобы мокап его не затёр.
BOT_SHOT = DOCS / "bot_mockup.png"
CAPTURE_BOT_SCRIPT = ROOT / "scripts" / "capture_bot_screenshot.py"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from converter import ConverterError, CryptoConverter  # noqa: E402
from gui import MainWindow  # noqa: E402


BOT_PREVIEW_TEMPLATE = """<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Crypto Bot Preview</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Segoe UI", system-ui, sans-serif;
      background: #0e1621;
      color: #f5f5f5;
      min-height: 100vh;
      display: flex;
      justify-content: center;
      padding: 24px;
    }}
    .chat {{
      width: 420px;
      background: #17212b;
      border-radius: 12px;
      overflow: hidden;
      box-shadow: 0 12px 40px rgba(0, 0, 0, 0.45);
    }}
    .header {{
      background: #242f3d;
      padding: 14px 16px;
      border-bottom: 1px solid #0e1621;
    }}
    .header .name {{ font-weight: 600; font-size: 15px; }}
    .header .sub {{ color: #8da2b5; font-size: 12px; margin-top: 2px; }}
    .messages {{ padding: 16px; display: flex; flex-direction: column; gap: 10px; }}
    .bubble {{
      max-width: 92%;
      padding: 10px 12px;
      border-radius: 12px;
      font-size: 14px;
      line-height: 1.45;
      white-space: pre-wrap;
    }}
    .user {{
      align-self: flex-end;
      background: #2b5278;
      border-bottom-right-radius: 4px;
    }}
    .bot {{
      align-self: flex-start;
      background: #182533;
      border-bottom-left-radius: 4px;
    }}
    .buttons {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 6px;
      margin-top: 8px;
    }}
    .btn {{
      background: #2b5278;
      color: #fff;
      border: none;
      border-radius: 8px;
      padding: 8px 6px;
      font-size: 12px;
      text-align: center;
    }}
    .btn.wide {{ grid-column: span 2; }}
    .time {{
      color: #8da2b5;
      font-size: 11px;
      margin-top: 4px;
      text-align: right;
    }}
    .note {{
      color: #6d7f92;
      font-size: 11px;
      text-align: center;
      padding: 10px 16px 14px;
    }}
  </style>
</head>
<body>
  <div class="chat">
    <div class="header">
      <div class="name">Crypto Currency Bot</div>
      <div class="sub">@romanov_crypto_currency_bot · бот</div>
    </div>
    <div class="messages">
      <div class="bubble user">/start<div class="time">{time_user}</div></div>
      <div class="bubble bot">{help_text}<div class="buttons">
        <div class="btn">BTC → RUB</div>
        <div class="btn">BTC → USD</div>
        <div class="btn">ETH → RUB</div>
        <div class="btn">ETH → USD</div>
        <div class="btn wide">Список монет</div>
        <div class="btn wide">Справка</div>
      </div><div class="time">{time_bot}</div></div>
      <div class="bubble user">/rate bitcoin rub<div class="time">{time_rate_cmd}</div></div>
      <div class="bubble bot">{rate_text}<div class="time">{time_rate}</div></div>
    </div>
    <div class="note">Превью интерфейса бота · живой демо: t.me/romanov_crypto_currency_bot</div>
  </div>
</body>
</html>
"""


def write_bot_preview(converter: CryptoConverter) -> Path:
    quote = converter.get_rate("bitcoin", "rub")
    rate_text = converter.format_quote(quote)
    help_text = (
        "Привет! Я конвертер криптовалют через CoinGecko API.\n\n"
        "Нажмите кнопку ниже или используйте команды:\n"
        "/rate &lt;крипта&gt; &lt;валюта&gt; — курс пары\n"
        "/crypto — список криптовалют\n"
        "/search &lt;имя&gt; — поиск криптовалюты\n"
        "/fiat — список фиатных валют"
    )
    now = datetime.now()
    t0 = now.strftime("%H:%M")
    html = BOT_PREVIEW_TEMPLATE.format(
        help_text=help_text,
        rate_text=rate_text,
        time_user=t0,
        time_bot=t0,
        time_rate_cmd=t0,
        time_rate=t0,
    )
    DOCS.mkdir(parents=True, exist_ok=True)
    BOT_PREVIEW_HTML.write_text(html, encoding="utf-8")
    return BOT_PREVIEW_HTML


def capture_desktop(converter: CryptoConverter) -> Path:
    app = QApplication.instance() or QApplication(sys.argv)
    window = MainWindow(converter, skip_coin_load=True)

    rub_index = window.currency_combo.findData("RUB")
    if rub_index >= 0:
        window.currency_combo.setCurrentIndex(rub_index)

    try:
        quote = converter.get_rate_by_codes("bitcoin", "RUB")
        window.rate_label.setText(
            f'Курс "{quote.crypto_id.upper()}" к\n'
            f'"{quote.currency_label}": {quote.rate:,.6f}'
        )
        window.date_label.setText(
            f"Дата: {quote.timestamp.strftime('%d.%m.%Y')}  "
            f"Время: {quote.timestamp.strftime('%H:%M')}"
        )
    except ConverterError:
        pass

    window.show()
    app.processEvents()

    pixmap = window.grab()
    DOCS.mkdir(parents=True, exist_ok=True)
    pixmap.save(str(DESKTOP_SHOT))

    QTimer.singleShot(0, app.quit)
    app.exec()
    return DESKTOP_SHOT


def main() -> int:
    print("Загрузка данных CoinGecko...")
    converter = CryptoConverter()
    try:
        converter.load_coins()
    except ConverterError as exc:
        print(f"Ошибка API: {exc}")
        return 1

    print("Создание превью бота...")
    preview_path = write_bot_preview(converter)
    print(f"  -> {preview_path}")

    print("Скриншот бота...")
    result = subprocess.run(
        [sys.executable, str(CAPTURE_BOT_SCRIPT)],
        cwd=ROOT,
        check=False,
    )
    if result.returncode == 0 and BOT_SHOT.exists():
        print(f"  -> {BOT_SHOT}")
    else:
        print("  Не удалось автоматически. Откройте docs/bot_preview.html в браузере.")

    print("Скриншот десктопа...")
    shot_path = capture_desktop(converter)
    print(f"  -> {shot_path}")

    print("\nГотово. Проверьте docs/ и обновите README при необходимости.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
