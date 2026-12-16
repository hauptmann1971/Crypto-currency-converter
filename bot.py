"""Telegram-бот конвертера криптовалют."""

from __future__ import annotations

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandObject
from aiogram.types import (
    BotCommand,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web

from config import (
    ENABLE_DB,
    TELEGRAM_BOT_TOKEN,
    WEBHOOK_BASE_URL,
    WEBHOOK_HOST,
    WEBHOOK_PATH,
    WEBHOOK_PORT,
    WEBHOOK_SECRET,
)
from converter import ConverterError, CryptoConverter, RateQuote
from db_logger import create_table, insert_data

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

converter = CryptoConverter()
dp = Dispatcher()

CRYPTO_PAGE_SIZE = 25

HELP_TEXT = (
    "Привет! Я конвертер криптовалют через CoinGecko API.\n\n"
    "Нажмите кнопку ниже или используйте команды:\n"
    "/rate <крипта> <валюта> — курс пары\n"
    "/top — топ-100 монет по капитализации с ценами\n"
    "/crypto — все монеты CoinGecko (по алфавиту)\n"
    "/search <имя> — поиск криптовалюты\n"
    "/fiat — список фиатных валют\n\n"
    "Примеры:\n"
    "  /rate bitcoin rub\n"
    "  /search solana"
)


def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="BTC → RUB", callback_data="rate:bitcoin:rub"),
                InlineKeyboardButton(text="BTC → USD", callback_data="rate:bitcoin:usd"),
            ],
            [
                InlineKeyboardButton(text="ETH → RUB", callback_data="rate:ethereum:rub"),
                InlineKeyboardButton(text="ETH → USD", callback_data="rate:ethereum:usd"),
            ],
            [
                InlineKeyboardButton(text="ADA → EUR", callback_data="rate:cardano:eur"),
                InlineKeyboardButton(text="SOL → USD", callback_data="rate:solana:usd"),
            ],
            [
                InlineKeyboardButton(text="ТОП 100", callback_data="menu:top"),
                InlineKeyboardButton(text="Все монеты", callback_data="menu:crypto"),
            ],
            [
                InlineKeyboardButton(text="Валюты", callback_data="menu:fiat"),
                InlineKeyboardButton(text="Справка", callback_data="menu:help"),
            ],
        ]
    )


def paged_keyboard(prefix: str, page: int, total_pages: int) -> InlineKeyboardMarkup:
    """Листалка страниц: общая для топ-100 и полного списка."""
    nav_buttons: list[InlineKeyboardButton] = []
    if page > 1:
        nav_buttons.append(
            InlineKeyboardButton(text="◀️ Назад", callback_data=f"{prefix}:{page - 1}")
        )
    nav_buttons.append(
        InlineKeyboardButton(text=f"{page}/{total_pages}", callback_data=f"{prefix}:noop")
    )
    if page < total_pages:
        nav_buttons.append(
            InlineKeyboardButton(text="Вперёд ▶️", callback_data=f"{prefix}:{page + 1}")
        )

    return InlineKeyboardMarkup(
        inline_keyboard=[
            nav_buttons,
            [InlineKeyboardButton(text="« В меню", callback_data="menu:main")],
        ]
    )


def format_rate_text(quote: RateQuote) -> str:
    text = converter.format_quote(quote)
    if ENABLE_DB and not insert_data(
        quote.crypto_id,
        quote.currency_code.lower(),
        quote.rate,
        quote.timestamp,
    ):
        text += "\n\n⚠️ Не удалось сохранить запрос в БД."
    return text


async def send_crypto_page(message: Message, page: int = 1) -> None:
    text = converter.format_crypto_page(page, page_size=CRYPTO_PAGE_SIZE)
    _, current_page, total_pages = converter.get_crypto_page(page, CRYPTO_PAGE_SIZE)
    await message.answer(
        text,
        reply_markup=paged_keyboard("crypto", current_page, total_pages),
    )


async def send_top_page(message: Message, page: int = 1) -> None:
    """Топ-100 по капитализации. Данные могли устареть — обновляем раз в 5 минут."""
    try:
        converter.ensure_top_coins()
    except ConverterError as exc:
        await message.answer(f"❌ {exc}", reply_markup=main_menu_keyboard())
        return
    text = converter.format_top_page(page, page_size=CRYPTO_PAGE_SIZE)
    _, current_page, total_pages = converter.get_top_page(page, CRYPTO_PAGE_SIZE)
    await message.answer(
        text,
        reply_markup=paged_keyboard("top", current_page, total_pages),
    )


async def send_rate(
    message: Message,
    crypto_query: str,
    currency_query: str,
    *,
    with_menu: bool = True,
) -> None:
    try:
        quote = converter.get_rate(crypto_query, currency_query)
        markup = main_menu_keyboard() if with_menu else None
        await message.answer(format_rate_text(quote), reply_markup=markup)
    except ConverterError as exc:
        await message.answer(f"❌ {exc}", reply_markup=main_menu_keyboard())


@dp.message(Command("start"))
async def cmd_start(message: Message) -> None:
    await message.answer(HELP_TEXT, reply_markup=main_menu_keyboard())


@dp.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP_TEXT, reply_markup=main_menu_keyboard())


@dp.message(Command("fiat"))
async def cmd_fiat(message: Message) -> None:
    lines = [f"{code} — {name}" for code, name in converter.currencies.items()]
    await message.answer(
        "Поддерживаемые валюты:\n" + "\n".join(lines),
        reply_markup=main_menu_keyboard(),
    )


@dp.message(Command("crypto"))
async def cmd_crypto(message: Message) -> None:
    await send_crypto_page(message, page=1)


@dp.message(Command("top"))
async def cmd_top(message: Message) -> None:
    await send_top_page(message, page=1)


@dp.message(Command("search"))
async def cmd_search(message: Message, command: CommandObject) -> None:
    if not command.args:
        await message.answer(
            "Укажите имя или часть имени.\nПример: /search bitcoin",
            reply_markup=main_menu_keyboard(),
        )
        return
    await message.answer(
        converter.format_crypto_search(command.args),
        reply_markup=main_menu_keyboard(),
    )


@dp.message(Command("rate"))
async def cmd_rate(message: Message, command: CommandObject) -> None:
    if not command.args:
        await message.answer(
            "Укажите пару через пробел или нажмите кнопку ниже.\n"
            "Пример: /rate bitcoin rub",
            reply_markup=main_menu_keyboard(),
        )
        return

    parts = command.args.split()
    if len(parts) < 2:
        await message.answer(
            "Нужно два аргумента: криптовалюта и валюта.\n"
            "Пример: /rate bitcoin rub",
            reply_markup=main_menu_keyboard(),
        )
        return

    await send_rate(message, parts[0], parts[1])


@dp.callback_query(F.data.startswith("rate:"))
async def on_rate_button(callback: CallbackQuery) -> None:
    if not callback.data or not callback.message:
        await callback.answer()
        return

    parts = callback.data.split(":")
    if len(parts) != 3:
        await callback.answer("Некорректная кнопка", show_alert=True)
        return

    _, crypto_query, currency_query = parts
    await callback.answer("Запрашиваю курс...")

    try:
        quote = converter.get_rate(crypto_query, currency_query)
        await callback.message.answer(
            format_rate_text(quote),
            reply_markup=main_menu_keyboard(),
        )
    except ConverterError as exc:
        await callback.message.answer(
            f"❌ {exc}",
            reply_markup=main_menu_keyboard(),
        )


@dp.callback_query(F.data.startswith("menu:"))
async def on_menu_button(callback: CallbackQuery) -> None:
    if not callback.data or not callback.message:
        await callback.answer()
        return

    action = callback.data.split(":", maxsplit=1)[1]
    if action == "main":
        await callback.message.answer(HELP_TEXT, reply_markup=main_menu_keyboard())
        await callback.answer()
        return
    if action == "help":
        await callback.message.answer(HELP_TEXT, reply_markup=main_menu_keyboard())
        await callback.answer()
        return
    if action == "fiat":
        lines = [f"{code} — {name}" for code, name in converter.currencies.items()]
        await callback.message.answer(
            "Поддерживаемые валюты:\n" + "\n".join(lines),
            reply_markup=main_menu_keyboard(),
        )
        await callback.answer()
        return
    if action == "crypto":
        await send_crypto_page(callback.message, page=1)
        await callback.answer()
        return
    if action == "top":
        await send_top_page(callback.message, page=1)
        await callback.answer()
        return

    await callback.answer()


@dp.callback_query(F.data.startswith("crypto:"))
async def on_crypto_page(callback: CallbackQuery) -> None:
    if not callback.data or not callback.message:
        await callback.answer()
        return

    action = callback.data.split(":", maxsplit=1)[1]
    if action == "noop":
        await callback.answer()
        return

    page = int(action)
    text = converter.format_crypto_page(page, page_size=CRYPTO_PAGE_SIZE)
    _, current_page, total_pages = converter.get_crypto_page(page, CRYPTO_PAGE_SIZE)
    await callback.message.edit_text(
        text,
        reply_markup=paged_keyboard("crypto", current_page, total_pages),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("top:"))
async def on_top_page(callback: CallbackQuery) -> None:
    if not callback.data or not callback.message:
        await callback.answer()
        return

    action = callback.data.split(":", maxsplit=1)[1]
    if action == "noop":
        await callback.answer()
        return

    try:
        converter.ensure_top_coins()
        page = int(action)
        text = converter.format_top_page(page, page_size=CRYPTO_PAGE_SIZE)
        _, current_page, total_pages = converter.get_top_page(page, CRYPTO_PAGE_SIZE)
        await callback.message.edit_text(
            text,
            reply_markup=paged_keyboard("top", current_page, total_pages),
        )
    except ConverterError as exc:
        await callback.answer(str(exc), show_alert=True)
        return
    await callback.answer()


async def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        logger.error("Задайте TELEGRAM_BOT_TOKEN в файле .env")
        sys.exit(1)

    if ENABLE_DB:
        create_table()

    try:
        converter.load_coins()
        logger.info("Загружено криптовалют: %s", converter.coins_count())
    except ConverterError as exc:
        logger.error("%s", exc)
        sys.exit(1)

    try:
        converter.load_top_coins()
        logger.info("Загружен топ-100, монет: %s", converter.top_coins_count())
    except ConverterError as exc:
        logger.warning("Топ-100 не загружен при старте: %s", exc)

    bot = Bot(token=TELEGRAM_BOT_TOKEN)
    await bot.set_my_commands(
        [
            BotCommand(command="rate", description="Курс: /rate bitcoin rub"),
            BotCommand(command="top", description="Топ-100 монет по капитализации"),
            BotCommand(command="crypto", description="Все монеты CoinGecko по алфавиту"),
            BotCommand(command="search", description="Поиск: /search ethereum"),
            BotCommand(command="fiat", description="Список фиатных валют"),
            BotCommand(command="help", description="Справка"),
        ]
    )

    if WEBHOOK_BASE_URL:
        webhook_url = f"{WEBHOOK_BASE_URL}{WEBHOOK_PATH}"
        app = web.Application()
        SimpleRequestHandler(
            dispatcher=dp,
            bot=bot,
            secret_token=WEBHOOK_SECRET or None,
        ).register(app, path=WEBHOOK_PATH)
        setup_application(app, dp, bot=bot)

        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, WEBHOOK_HOST, WEBHOOK_PORT)
        await site.start()

        await bot.set_webhook(
            url=webhook_url,
            secret_token=WEBHOOK_SECRET or None,
            drop_pending_updates=False,
        )
        logger.info(
            "Webhook установлен: %s (локально %s:%s%s)",
            webhook_url,
            WEBHOOK_HOST,
            WEBHOOK_PORT,
            WEBHOOK_PATH,
        )
        logger.info("Бот запущен в режиме webhook. Остановка: Ctrl+C")
        try:
            await asyncio.Event().wait()
        finally:
            await runner.cleanup()
    else:
        # Защита от чужого webhook: пока он установлен на стороне Telegram,
        # getUpdates (polling) возвращает 409 Conflict. Сбрасываем webhook при старте.
        try:
            await bot.delete_webhook(drop_pending_updates=False)
            logger.info("Webhook сброшен (если был установлен)")
        except Exception as exc:
            logger.warning("Не удалось сбросить webhook при старте: %s", exc)

        logger.info("Бот запущен. Остановка: Ctrl+C")
        await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
