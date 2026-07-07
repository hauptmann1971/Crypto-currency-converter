# Как записать GIF для Kwork

GIF 15–30 секунд сильно повышает кликабельность кворка. Нужен короткий ролик, где бот отвечает на `/rate` или нажатие кнопки.

## Подготовка

1. Запустите бота локально:
   ```powershell
   cd C:\Users\romanov\.cursor\projects\empty-window\crypto-converter-review
   py -3 bot.py
   ```
2. Откройте Telegram → [@romanov_crypto_currency_bot](https://t.me/romanov_crypto_currency_bot).

## Сценарий записи (20–25 сек)

1. `/start` — появляется меню с кнопками (3 сек)
2. Нажать **BTC → RUB** или отправить `/rate bitcoin rub` (5 сек)
3. Показать ответ с курсом (5 сек)
4. `/search solana` — показать поиск (5 сек)
5. Конец

## Windows — запись экрана

**Встроенно:** `Win + G` → Xbox Game Bar → «Запись» (или `Win + Alt + R`).

**Telegram Desktop:** удобнее записывать окно чата, а не весь экран.

## Конвертация в GIF

1. Обрежьте видео до 15–30 сек (Clipchamp, CapCut или встроенный «Ножницы» / Photos).
2. Конвертируйте в GIF:
   - https://ezgif.com/video-to-gif
   - или FFmpeg: `ffmpeg -i demo.mp4 -vf "fps=10,scale=480:-1" docs/demo_bot.gif`

3. Сохраните как `docs/demo_bot.gif` и загрузите в галерею кворка на Kwork.

## Советы

- Разрешение 480–720 px по ширине — достаточно для Kwork
- 8–12 кадров/сек — файл меньше, грузится быстрее
- Не показывайте токен бота, `.env` и личные данные в кадре
