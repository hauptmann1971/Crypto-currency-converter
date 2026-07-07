"""Десктопный интерфейс конвертера на PySide6."""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QCompleter,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from config import (
    BUTTON_TEXT,
    CRYPTO_CURRENCIES,
    CRYPTO_CURRENCY_LABEL_TEXT,
    CURRENCY_LABEL_TEXT,
    DEFAULT_CRYPTO,
    DEFAULT_CURRENCY_NAME,
    ENABLE_DB,
    MAIN_WINDOW_TITLE,
    MAIN_WINDOW_TITLE_ICON,
)
from converter import ConverterError, CryptoConverter, RateQuote
from db_logger import create_table, insert_data

WINDOW_WIDTH = 520
WINDOW_HEIGHT = 520

APP_STYLE = """
QMainWindow {
    background-color: #f3f4f6;
}
QFrame#card {
    background-color: #ffffff;
    border: 1px solid #e5e7eb;
    border-radius: 16px;
}
QLabel#title {
    color: #111827;
    font-size: 22px;
    font-weight: 700;
}
QLabel#subtitle {
    color: #6b7280;
    font-size: 13px;
}
QLabel#field-label {
    color: #374151;
    font-size: 13px;
    font-weight: 600;
}
QLabel#rate {
    color: #111827;
    font-size: 18px;
    font-weight: 600;
}
QLabel#date {
    color: #6b7280;
    font-size: 13px;
}
QLabel#status {
    color: #6b7280;
    font-size: 12px;
}
QLabel#hint {
    color: #6b7280;
    font-size: 12px;
    line-height: 1.4;
}
QComboBox {
    background-color: #ffffff;
    border: 1px solid #d1d5db;
    border-radius: 10px;
    padding: 10px 12px;
    min-height: 20px;
}
QComboBox:focus {
    border: 1px solid #2563eb;
}
QComboBox::drop-down {
    border: none;
    width: 28px;
}
QPushButton {
    background-color: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 10px;
    padding: 12px 18px;
    font-size: 14px;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #1d4ed8;
}
QPushButton:pressed {
    background-color: #1e40af;
}
QPushButton:disabled {
    background-color: #93c5fd;
}
"""


class LoadCoinsWorker(QThread):
    finished_ok = Signal()
    failed = Signal(str)

    def __init__(self, converter: CryptoConverter) -> None:
        super().__init__()
        self._converter = converter

    def run(self) -> None:
        try:
            self._converter.load_coins()
            self.finished_ok.emit()
        except ConverterError as exc:
            self.failed.emit(str(exc))


class FetchRateWorker(QThread):
    finished_ok = Signal(object)
    failed = Signal(str)

    def __init__(
        self,
        converter: CryptoConverter,
        crypto_id: str,
        currency_code: str,
    ) -> None:
        super().__init__()
        self._converter = converter
        self._crypto_id = crypto_id
        self._currency_code = currency_code

    def run(self) -> None:
        try:
            quote = self._converter.get_rate_by_codes(self._crypto_id, self._currency_code)
            self.finished_ok.emit(quote)
        except ConverterError as exc:
            self.failed.emit(str(exc))


class MainWindow(QMainWindow):
    def __init__(self, converter: CryptoConverter, *, skip_coin_load: bool = False) -> None:
        super().__init__()
        self._converter = converter
        self._load_worker: LoadCoinsWorker | None = None
        self._rate_worker: FetchRateWorker | None = None

        self.setWindowTitle(MAIN_WINDOW_TITLE)
        self.resize(WINDOW_WIDTH, WINDOW_HEIGHT)
        if MAIN_WINDOW_TITLE_ICON.exists():
            self.setWindowIcon(QIcon(str(MAIN_WINDOW_TITLE_ICON)))

        self._build_ui()
        if skip_coin_load and self._converter.coins_count() > len(CRYPTO_CURRENCIES):
            self._on_coins_loaded()
        else:
            self._start_loading_coins()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)

        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(24, 24, 24, 24)

        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(14)
        card_layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("Конвертер криптовалют")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle = QLabel("Актуальные курсы через CoinGecko API")
        subtitle.setObjectName("subtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.status_label = QLabel("Загрузка списка криптовалют...")
        self.status_label.setObjectName("status")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        crypto_label = QLabel(CRYPTO_CURRENCY_LABEL_TEXT)
        crypto_label.setObjectName("field-label")
        self.crypto_combo = QComboBox()
        self.crypto_combo.setEditable(True)
        self.crypto_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.crypto_combo.setEnabled(False)

        crypto_hint = QLabel(
            "Подсказка: введите часть названия или id (bitcoin, eth, solana) — "
            "список предложит подходящие варианты. Или откройте список ▼ и пролистайте."
        )
        crypto_hint.setObjectName("hint")
        crypto_hint.setWordWrap(True)

        currency_label = QLabel(CURRENCY_LABEL_TEXT)
        currency_label.setObjectName("field-label")
        self.currency_combo = QComboBox()
        for code, name in self._converter.currencies.items():
            self.currency_combo.addItem(name, code)
        default_currency_index = self.currency_combo.findText(DEFAULT_CURRENCY_NAME)
        if default_currency_index >= 0:
            self.currency_combo.setCurrentIndex(default_currency_index)

        self.rate_label = QLabel("Выберите пару и нажмите «Получить курс»")
        self.rate_label.setObjectName("rate")
        self.rate_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.rate_label.setWordWrap(True)

        self.date_label = QLabel("")
        self.date_label.setObjectName("date")
        self.date_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.fetch_button = QPushButton(BUTTON_TEXT)
        self.fetch_button.setEnabled(False)
        self.fetch_button.clicked.connect(self._on_fetch_rate)

        card_layout.addWidget(title)
        card_layout.addWidget(subtitle)
        card_layout.addWidget(self.status_label)
        card_layout.addSpacing(8)
        card_layout.addWidget(crypto_label)
        card_layout.addWidget(self.crypto_combo)
        card_layout.addWidget(crypto_hint)
        card_layout.addWidget(currency_label)
        card_layout.addWidget(self.currency_combo)
        card_layout.addSpacing(8)
        card_layout.addWidget(self.rate_label)
        card_layout.addWidget(self.date_label)

        button_row = QHBoxLayout()
        button_row.addStretch()
        button_row.addWidget(self.fetch_button)
        button_row.addStretch()
        card_layout.addLayout(button_row)

        root_layout.addWidget(card)

    def _start_loading_coins(self) -> None:
        self._load_worker = LoadCoinsWorker(self._converter)
        self._load_worker.finished_ok.connect(self._on_coins_loaded)
        self._load_worker.failed.connect(self._on_coins_failed)
        self._load_worker.start()

    def _on_coins_loaded(self) -> None:
        self.crypto_combo.clear()
        items = sorted(
            self._converter.crypto_currencies.items(),
            key=lambda item: item[1].lower(),
        )
        for coin_id, name in items:
            self.crypto_combo.addItem(name, coin_id)

        default_index = self.crypto_combo.findData(DEFAULT_CRYPTO)
        if default_index >= 0:
            self.crypto_combo.setCurrentIndex(default_index)

        names = [self.crypto_combo.itemText(index) for index in range(self.crypto_combo.count())]
        completer = QCompleter(names)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.crypto_combo.setCompleter(completer)

        self.crypto_combo.setEnabled(True)
        self.fetch_button.setEnabled(True)
        self.status_label.setText(
            f"Загружено криптовалют: {self._converter.coins_count():,}".replace(",", " ")
        )

    def _on_coins_failed(self, message: str) -> None:
        self.status_label.setText("Не удалось загрузить список монет")
        QMessageBox.critical(self, "Ошибка", message)

    def _selected_crypto_id(self) -> str:
        coin_id = self.crypto_combo.currentData()
        if coin_id:
            return str(coin_id)

        text = self.crypto_combo.currentText().strip()
        return self._converter.resolve_crypto_id(text)

    def _selected_currency_code(self) -> str:
        currency_code = self.currency_combo.currentData()
        if currency_code:
            return str(currency_code)
        return self._converter.resolve_currency_code(self.currency_combo.currentText())

    def _on_fetch_rate(self) -> None:
        try:
            crypto_id = self._selected_crypto_id()
            currency_code = self._selected_currency_code()
        except ConverterError as exc:
            QMessageBox.warning(self, "Ошибка", str(exc))
            return

        self.fetch_button.setEnabled(False)
        self.rate_label.setText("Запрос курса...")
        self.date_label.setText("")

        self._rate_worker = FetchRateWorker(self._converter, crypto_id, currency_code)
        self._rate_worker.finished_ok.connect(self._on_rate_loaded)
        self._rate_worker.failed.connect(self._on_rate_failed)
        self._rate_worker.start()

    def _on_rate_loaded(self, quote: RateQuote) -> None:
        self.fetch_button.setEnabled(True)
        self.rate_label.setText(
            f'Курс "{quote.crypto_id.upper()}" к\n'
            f'"{quote.currency_label}": {quote.rate:,.6f}'
        )
        self.date_label.setText(
            f"Дата: {quote.timestamp.strftime('%d.%m.%Y')}  "
            f"Время: {quote.timestamp.strftime('%H:%M')}"
        )

        if ENABLE_DB and not insert_data(
            quote.crypto_id,
            quote.currency_code.lower(),
            quote.rate,
            quote.timestamp,
        ):
            QMessageBox.warning(self, "База данных", "Не удалось сохранить запрос в БД.")

    def _on_rate_failed(self, message: str) -> None:
        self.fetch_button.setEnabled(True)
        self.rate_label.setText("Не удалось получить курс")
        self.date_label.setText("")
        QMessageBox.warning(self, "Ошибка", message)


def run_desktop() -> None:
    if ENABLE_DB:
        create_table()
    else:
        print("[info] Режим без БД. Чтобы включить логирование, задайте ENABLE_DB=true в .env")

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(APP_STYLE)

    converter = CryptoConverter()
    window = MainWindow(converter)
    window.show()
    sys.exit(app.exec())
