#!/bin/zsh
set -eu
cd "${0:A:h}"
umask 077
PYTHON=/Library/Frameworks/Python.framework/Versions/3.13/bin/python3
if [[ ! -x "$PYTHON" ]]; then PYTHON=python3; fi
if [[ -x .venv/bin/python3 ]]; then PYTHON=.venv/bin/python3; fi
if [[ ! -e .env ]]; then
    "$PYTHON" - <<'PY'
from getpass import getpass
token = getpass('Telegram BotFather token: ').strip()
if ':' not in token or not token.split(':')[0].isdigit():
    raise SystemExit('Неверный формат токена · Токен пішімі қате')
key = getpass('Gemini API key (paid service required for sensitive data): ').strip()
if not key:
    raise SystemExit('GEMINI_API_KEY kerak.')
with open('.env', 'x') as config:
    from pathlib import Path
    template = Path('.env.example').read_text()
    config.write(template.replace('GEMINI_API_KEY=', 'GEMINI_API_KEY=' + key, 1)
                         .replace('BOT_TOKEN=', 'BOT_TOKEN=' + token, 1))

PY
fi
exec "$PYTHON" bot.py
