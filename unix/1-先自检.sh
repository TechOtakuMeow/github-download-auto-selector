#!/bin/sh
# 环境自检。装完先跑这个。
cd "$(dirname "$0")" || exit 1
. ./_findpy.sh || exit 1
exec "$PY" scripts/doctor.py "$@"
