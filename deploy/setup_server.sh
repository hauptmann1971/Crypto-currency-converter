#!/bin/bash
# Установка бота на Ubuntu VPS (Beget). Запуск: sudo bash setup_server.sh
set -euo pipefail

APP_DIR="/opt/crypto-converter"
BOT_HOME="/var/lib/crypto-bot"
REPO_URL="https://github.com/hauptmann1971/Crypto-currency-converter.git"
SERVICE_NAME="crypto-bot"

if [[ "${EUID}" -ne 0 ]]; then
  echo "Запустите от root: sudo bash setup_server.sh"
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3 python3-venv python3-pip git ca-certificates

if ! id botuser &>/dev/null; then
  useradd --system --home-dir "${BOT_HOME}" --shell /bin/bash botuser
fi

mkdir -p "${APP_DIR}" "${BOT_HOME}"
chown botuser:botuser "${APP_DIR}" "${BOT_HOME}"

if [[ ! -d "${APP_DIR}/.git" ]]; then
  sudo -u botuser git clone "${REPO_URL}" "${APP_DIR}"
else
  sudo -u botuser git -C "${APP_DIR}" pull --ff-only
fi

sudo -u botuser python3 -m venv "${APP_DIR}/venv"
sudo -u botuser "${APP_DIR}/venv/bin/pip" install --upgrade pip
sudo -u botuser "${APP_DIR}/venv/bin/pip" install -r "${APP_DIR}/requirements-bot.txt"

if [[ ! -f "${APP_DIR}/.env" ]]; then
  sudo -u botuser cp "${APP_DIR}/.env.example" "${APP_DIR}/.env"
  echo ""
  echo "Создан ${APP_DIR}/.env — укажите TELEGRAM_BOT_TOKEN и перезапустите сервис."
fi

install -m 644 "${APP_DIR}/deploy/crypto-bot.service" "/etc/systemd/system/${SERVICE_NAME}.service"
install -m 755 "${APP_DIR}/deploy/crypto-bot-alert.sh" /usr/local/bin/crypto-bot-alert.sh
install -m 644 "${APP_DIR}/deploy/crypto-bot-alert.service" /etc/systemd/system/crypto-bot-alert.service
systemctl daemon-reload
systemctl enable "${SERVICE_NAME}"

if grep -q "your_bot_token_from_BotFather" "${APP_DIR}/.env" 2>/dev/null; then
  echo "Токен не настроен. Отредактируйте ${APP_DIR}/.env"
  exit 0
fi

if ! grep -qE '^TELEGRAM_ADMIN_CHAT_ID=[0-9]+' "${APP_DIR}/.env" 2>/dev/null; then
  echo "TELEGRAM_ADMIN_CHAT_ID не задан — алерты о падении будут только в journal."
  echo "Свой ID можно узнать у @userinfobot и дописать в ${APP_DIR}/.env"
fi

systemctl restart "${SERVICE_NAME}"
systemctl --no-pager status "${SERVICE_NAME}"
