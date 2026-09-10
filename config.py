# -*- coding: utf-8 -*-
"""Konfiguratsiya: config.json yoki muhit o'zgaruvchilaridan o'qiladi."""
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
FONTS_DIR = os.path.join(BASE_DIR, "fonts")
TMP_DIR = os.path.join(DATA_DIR, "tmp")
TEMPLATES_DIR = os.path.join(DATA_DIR, "templates")
DB_PATH = os.path.join(DATA_DIR, "certbot.db")

for _d in (DATA_DIR, FONTS_DIR, TMP_DIR, TEMPLATES_DIR):
    os.makedirs(_d, exist_ok=True)

_cfg = {}
_cfg_path = os.path.join(BASE_DIR, "config.json")
if os.path.exists(_cfg_path):
    with open(_cfg_path, "r", encoding="utf-8") as f:
        _cfg = json.load(f)


def _get(key, default=None):
    val = os.environ.get(key)
    if val not in (None, ""):
        return val
    return _cfg.get(key, default)


BOT_TOKEN = str(_get("BOT_TOKEN", "")).strip()

_admins = _get("ADMINS", [])
if isinstance(_admins, str):
    _admins = [p for p in _admins.replace(";", ",").split(",") if p.strip()]
ADMINS = []
for a in _admins:
    try:
        ADMINS.append(int(str(a).strip()))
    except (TypeError, ValueError):
        pass

TZ_OFFSET = int(_get("TZ_OFFSET", 5))  # Toshkent = UTC+5

# Preview rasm eni (piksel). Kichikroq = tezroq va yengilroq.
PREVIEW_WIDTH = int(_get("PREVIEW_WIDTH", 1000))

if not BOT_TOKEN:
    raise SystemExit(
        "BOT_TOKEN topilmadi!\n"
        "config.json.example faylini config.json deb nusxalab, token va admin ID ni yozing."
    )
