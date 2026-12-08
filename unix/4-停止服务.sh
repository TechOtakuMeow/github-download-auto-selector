#!/bin/sh
# 停掉 3-本地服务.sh --background 起的那个进程。
cd "$(dirname "$0")" || exit 1

if [ ! -f .serve.pid ]; then
    echo "  没有记录到后台服务，不用停。"
    exit 0
fi

PID=$(cat .serve.pid)
if [ -z "$PID" ]; then
    rm -f .serve.pid
    echo "  pid 文件是空的，已删。"
    exit 1
fi

if kill "$PID" 2>/dev/null; then
    echo "  已停止（PID ${PID}）。"
else
    echo "  PID ${PID} 已经不在了，清理记录。"
fi
rm -f .serve.pid .serve-url.txt
