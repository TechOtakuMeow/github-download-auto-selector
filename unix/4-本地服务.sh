#!/bin/sh
# 把测速结果开成本机只读服务，给油猴脚本自动取。只监听 127.0.0.1，不上传任何东西。
#   ./4-本地服务.sh              前台，Ctrl+C 停止（默认端口 8899）
#   ./4-本地服务.sh 9000         换端口
#   ./4-本地服务.sh --background 后台静默，用 5-停止服务.sh 关
cd "$(dirname "$0")" || exit 1
. ./_findpy.sh || exit 1

BG=0
PORT=""
for arg in "$@"; do
    case "$arg" in
        --background|-b) BG=1 ;;
        *) PORT="$arg" ;;
    esac
done
[ -z "$PORT" ] && PORT=8899

echo ""
echo "  GitHub下载幻镜 · 本地结果服务"
echo "  端口 ${PORT}，只监听 127.0.0.1。"
echo ""

if [ "$BG" = "1" ]; then
    rm -f .serve-url.txt .serve.pid
    nohup "$PY" scripts/serve_result.py --port "$PORT" --log 服务日志.txt --pid .serve.pid >/dev/null 2>&1 &
    sleep 1
    if [ -f .serve-url.txt ]; then
        echo "  已在后台运行。地址："
        echo ""
        echo "    $(cat .serve-url.txt)"
        echo ""
        echo "  把它填进油猴菜单「🔗 本机结果地址」。"
        echo "  停止：./5-停止服务.sh"
    else
        echo "  [!] 没起来，看看 服务日志.txt"
    fi
    exit 0
fi

echo "  Ctrl+C 停止。"
exec "$PY" scripts/serve_result.py --port "$PORT"
