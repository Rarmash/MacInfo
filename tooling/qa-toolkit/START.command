#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
export PYTHONDONTWRITEBYTECODE=1
if [ "$(/usr/bin/uname -s)" = Darwin ] && [ "$(command -v python3 || true)" = /usr/bin/python3 ] && [ ! -x /Library/Developer/CommandLineTools/usr/bin/python3 ] && ! /usr/bin/xcode-select -p >/dev/null 2>&1; then
    printf '%s\n' 'Нужен установленный Python 3.10+ (python.org или существующий пакетный Python). Toolkit ничего не устанавливает.'
    exit 1
fi
if ! command -v python3 >/dev/null 2>&1; then
    printf '%s\n' 'Не найден Python 3.10+. Установи Python отдельно и снова открой START.command.'
    exit 1
fi
exec python3 -m toolkit "$@"
