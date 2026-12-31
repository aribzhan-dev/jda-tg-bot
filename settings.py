import os
from pathlib import Path

KEYS = {'BOT_TOKEN','GEMINI_API_KEY','GEMINI_MODEL','DB_PATH'}


def load_env(path=Path(__file__).with_name('.env')):
    if not path.is_file():
        return
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        key, sep, value = line.partition('=')
        key, value = key.strip(), value.strip()
        if sep and key in KEYS:
            if len(value) >= 2 and value[0] in ("'", '"') and value[-1] == value[0]:
                value = value[1:-1]
            os.environ.setdefault(key, value)
