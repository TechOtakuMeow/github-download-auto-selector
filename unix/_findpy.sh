#!/bin/sh
# Locate a usable Python 3 and export PY. Sourced by the other scripts, so it must
# use `return` instead of `exit` when run from a shell.
# Order: python3 -> python -> /usr/bin/python3 (macOS system stub still counts,
# we only check that it runs and is 3.8+).

PY=""
for c in python3 python; do
    if command -v "$c" >/dev/null 2>&1; then
        PY="$(command -v "$c")"
        break
    fi
done
if [ -z "$PY" ] && [ -x /usr/bin/python3 ]; then
    PY=/usr/bin/python3
fi

if [ -z "$PY" ]; then
    echo ""
    echo "[!] 没找到 Python 3。"
    echo "    macOS：装命令行工具  xcode-select --install"
    echo "    或从 python.org 装一个：https://www.python.org/downloads/"
    echo "    Debian/Ubuntu：sudo apt install python3"
    echo "    Fedora/RHEL：  sudo dnf install python3"
    echo ""
    return 1 2>/dev/null || exit 1
fi

if ! "$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' 2>/dev/null; then
    echo ""
    echo "[!] $PY 版本太旧，需要 3.8 以上。"
    echo "    当前：$("$PY" -V 2>&1)"
    echo ""
    return 1 2>/dev/null || exit 1
fi

return 0 2>/dev/null || exit 0
