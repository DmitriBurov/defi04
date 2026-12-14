#!/usr/bin/env bash
# Добавить картинки в ленту defi04.ru.
#   bash add.sh --tags "персонаж цвета взрыв" "C:/путь/картинка.png"
#   bash add.sh "файл1.png" "файл2.png"   (теги спросит в консоли)
set -euo pipefail
cd "$(dirname "$0")"
PY="D:/hermes/hermes-agent/venv/Scripts/python.exe"
[ -x "$PY" ] || PY=python
exec "$PY" tools/add.py "$@"
