#!/bin/sh
# Прежний вызов с одним или несколькими отпечатками остаётся рабочим.
set -eu
exec python3 "$(dirname "$0")/assetlinks.py" "$@"
