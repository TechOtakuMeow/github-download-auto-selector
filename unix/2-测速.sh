#!/bin/sh
# 测速。不带参数就是全部节点、单轮、每节点下完整文件，流量上限约 800 MB（慢的会提前掐断）。
# 想改：./2-测速.sh --rounds 2 --sample-mb 8
cd "$(dirname "$0")" || exit 1
. ./_findpy.sh || exit 1

echo ""
echo "  GitHub下载幻镜 · 测速"
echo "  默认：全部节点、单轮，每节点下完整文件。随时 Ctrl+C 中止。"
echo ""

exec "$PY" scripts/speedtest.py "$@"
