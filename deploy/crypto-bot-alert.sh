#!/usr/bin/env bash
# Уведомление в Telegram о падении сервиса.
# Запускается systemd через OnFailure=<unit>.
# Требует в /opt/crypto-converter/.env:
#   TELEGRAM_BOT_TOKEN=...        (обязательно)
#   TELEGRAM_ADMIN_CHAT_ID=...    (обязательно, иначе только запись в journal)
set -u

UNIT="${1:-crypto-bot}"
ENV_FILE="/opt/crypto-converter/.env"
HOST="$(hostname)"
TS="$(date '+%d.%m.%Y %H:%M %Z')"

get_env() {
  grep -E "^${1}=" "$ENV_FILE" 2>/dev/null | head -1 | cut -d= -f2- | tr -d '"'\''\r' | sed 's/[[:space:]]*$//'
}

TOKEN="$(get_env TELEGRAM_BOT_TOKEN)"
CHAT="$(get_env TELEGRAM_ADMIN_CHAT_ID)"

log() { logger -t crypto-bot-alert -- "$*"; }

if [ -z "$TOKEN" ] || [ -z "$CHAT" ]; then
  log "СЕРВИС ${UNIT} УПАЛ. Уведомление не отправлено: не задан TELEGRAM_ADMIN_CHAT_ID (или токен) в ${ENV_FILE}"
  exit 0
fi

TAIL="$(journalctl -u "$UNIT" -n 6 --no-pager --output=short-iso 2>/dev/null | tail -6)"
TEXT="🔴 ${UNIT} упал на ${HOST}
Время: ${TS}

Последние строки:
${TAIL}"

RESP="$(curl -sS --max-time 15 -X POST \
  "https://api.telegram.org/bot${TOKEN}/sendMessage" \
  --data-urlencode "chat_id=${CHAT}" \
  --data-urlencode "text=${TEXT}" \
  --data-urlencode "disable_web_page_preview=true" 2>&1)"

if printf '%s' "$RESP" | grep -q '"ok":true'; then
  log "алерт отправлен в чат ${CHAT}"
  exit 0
else
  log "не удалось отправить алерт: $(printf '%s' "$RESP" | head -c 300)"
  exit 1
fi
