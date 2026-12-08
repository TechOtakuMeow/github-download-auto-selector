#!/bin/sh
# 定时测速（crontab）。不加参数就走问答，问完再确认一次才写进系统。
# 也可以直接给：./2-定时测速.sh 7 03:00
cd "$(dirname "$0")" || exit 1
. ./_findpy.sh || exit 1

echo ""
echo "  GitHub下载幻镜 · 定时测速"
echo "  ================================"
echo "  会往你的 crontab 里写一条带标记的记录，随时可以删。"
echo ""

DAYS="${1:-}"
TM="${2:-}"

if [ -z "$DAYS" ]; then
    printf '  每隔几天跑一次？[1-30，默认 7] '
    read -r DAYS
    if [ -z "$DAYS" ]; then DAYS=7; fi
fi
if [ -z "$TM" ]; then
    printf '  几点开始跑？[HH:MM，默认 03:00] '
    read -r TM
    if [ -z "$TM" ]; then TM=03:00; fi
fi

echo ""
"$PY" scripts/install_schedule.py --every-days "$DAYS" --time "$TM"
if [ $? -ne 0 ]; then
    echo ""
    echo "  [!] 输入有问题，什么都没改。"
    exit 1
fi

echo ""
printf '  确认写入？[y/N] '
read -r OK
case "$OK" in
    y|Y)
        "$PY" scripts/install_schedule.py --every-days "$DAYS" --time "$TM" --yes
        echo ""
        echo "  已写入。查看：crontab -l"
        echo "  删除：  ./2-定时测速.sh --remove --yes   或  python3 scripts/install_schedule.py --remove --yes"
        ;;
    *)
        echo ""
        echo "  已取消，什么都没改。"
        ;;
esac
