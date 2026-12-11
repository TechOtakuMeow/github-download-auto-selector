#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# GitHub下载幻镜 · github-download-auto-selector
# Copyright (C) 2026 TechOtakuMeow
# SPDX-License-Identifier: GPL-3.0-or-later

"""定时测速：Windows 用 schtasks，Linux / macOS 用 crontab。三个平台同一支脚本。

    python3 src/install_schedule.py                    # 只看计划，不动系统
    python3 src/install_schedule.py --yes              # 真的注册：每周日 03:00
    python3 src/install_schedule.py --day 1 --time 04:30 --yes
    python3 src/install_schedule.py --remove --yes     # 删掉

不带 --yes 永远只打印。改用户机器的事，应该用户自己点头。
"""
import argparse
import io
import os
import shutil
import subprocess
import sys

TASK_NAME = "GitHubDownloadSelector-Speedtest"
MARK_BEGIN = "# >>> github-download-auto-selector >>>"
MARK_END = "# <<< github-download-auto-selector <<<"
WEEK = ["周日", "周一", "周二", "周三", "周四", "周五", "周六"]
IS_WIN = os.name == "nt"


def tool_root():
    """数据文件（config.ini / 池子 / 测速结果）所在目录。

    源码布局是 src/（与脚本同层）；包内布局是脚本目录的上一级
    （脚本在 scripts/ 里，数据放在用户看得见的包根）。两处都认。
    """
    here = os.path.dirname(os.path.abspath(__file__))
    for cand in (here, os.path.dirname(here)):
        if os.path.isfile(os.path.join(cand, "config.ini")):
            return cand
    return here


def build_cmd(root, max_nodes, rounds):
    py = sys.executable or ("python" if IS_WIN else "python3")
    # 测速脚本永远和本文件同目录：仓库里在 src/，包里在 scripts/
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "speedtest.py")
    cmd = [py, script, "--rounds", str(rounds), "--quiet", "--yes"]
    if max_nodes > 0:
        cmd[2:2] = ["--max-nodes", str(max_nodes)]
    return cmd


def _q(p):
    """POSIX shell 单引号转义：目录带空格也不会把 cron 行拆散。"""
    return "'" + p.replace("'", "'\\''") + "'"


def run(cmd, check=False):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if check and p.returncode != 0:
        raise SystemExit("命令失败：%s\n%s%s" % (" ".join(cmd), p.stdout, p.stderr))
    return p


# ---------------- Windows ----------------
def win_task_exists():
    p = run(["schtasks", "/Query", "/TN", TASK_NAME])
    return p.returncode == 0


def win_create(root, day, hour, minute, max_nodes, rounds, yes, every_days=7):
    cmd = build_cmd(root, max_nodes, rounds)
    # /TR 里两个路径都加引号：python 装在 "Program Files" 下也不会断
    tr = '"%s" "%s" %s' % (cmd[0], cmd[1], " ".join(cmd[2:]))
    if every_days == 7:
        schedule = ["/SC", "WEEKLY", "/D", ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"][day]]
    else:
        schedule = ["/SC", "DAILY", "/MO", str(every_days)]
    args = (["schtasks", "/Create", "/TN", TASK_NAME] + schedule +
            ["/ST", "%02d:%02d" % (hour, minute), "/TR", tr, "/F"])
    if not yes:
        print("将要执行：")
        print("  " + subprocess.list2cmdline(args))
        return
    p = run(args)
    if p.returncode != 0:
        raise SystemExit("注册失败：\n%s%s" % (p.stdout, p.stderr))
    print(p.stdout.strip() or "已注册计划任务：%s" % TASK_NAME)


def win_remove(yes):
    if not win_task_exists():
        print("没有找到计划任务 %s，无需删除。" % TASK_NAME)
        return
    if not yes:
        print("将要删除计划任务：%s" % TASK_NAME)
        return
    p = run(["schtasks", "/Delete", "/TN", TASK_NAME, "/F"])
    if p.returncode != 0:
        raise SystemExit("删除失败：\n%s%s" % (p.stdout, p.stderr))
    print("已删除计划任务：%s" % TASK_NAME)


# ---------------- Linux / macOS ----------------
def read_crontab():
    p = run(["crontab", "-l"])
    return p.stdout if p.returncode == 0 else ""


def write_crontab(text):
    p = subprocess.run(["crontab", "-"], input=text, text=True, capture_output=True)
    if p.returncode != 0:
        raise SystemExit("写 crontab 失败：\n%s" % p.stderr)


def strip_block(text):
    out, skip = [], False
    for line in text.splitlines():
        if line.strip() == MARK_BEGIN:
            skip = True
            continue
        if line.strip() == MARK_END:
            skip = False
            continue
        if not skip:
            out.append(line)
    return "\n".join([l for l in out if l.strip()])


def nix_install(root, day, hour, minute, max_nodes, rounds, yes, remove, every_days=7):
    if shutil.which("crontab") is None:
        raise SystemExit("这台机器没有 crontab（容器里常见）。要么手写 systemd timer，要么换个环境。")
    current = read_crontab()
    cleaned = strip_block(current)

    if remove:
        if current == cleaned or MARK_BEGIN not in current:
            print("crontab 里没有本项目的条目，无需删除。")
            return
        if not yes:
            print("将从 crontab 删除这一段：")
            print("\n".join(l for l in current.splitlines() if MARK_BEGIN in l or MARK_END in l or "speedtest.py" in l))
            print("\n确认后加 --yes 再跑一次。")
            return
        write_crontab(cleaned + "\n")
        print("已删除定时任务。")
        return

    cmd = " ".join(_q(c) for c in build_cmd(root, max_nodes, rounds))
    # cron 没有「每 N 天」的原生写法，用 day-of-month 的 */N 近似（每月 1、N+1、2N+1… 跑）
    dom = "*" if every_days == 1 else "*/%d" % every_days
    log = os.path.join(root, "dist", "speedtest.log")
    line = "%d %d %s * * cd %s && %s >> %s 2>&1" % (
        minute, hour, dom, _q(root), cmd, _q(log))

    print("将要写入 crontab：")
    print("  " + line)
    if not yes:
        return
    os.makedirs(os.path.join(root, "dist"), exist_ok=True)
    write_crontab((cleaned + "\n" if cleaned else "") + MARK_BEGIN + "\n" + line + "\n" + MARK_END + "\n")
    print("已写入 crontab。用 crontab -l 查看，或加 --remove --yes 删除。")


def main():
    ap = argparse.ArgumentParser(description="注册 / 删除定时测速")
    ap.add_argument("--skill-dir", default=tool_root())
    ap.add_argument("--every-days", type=int, default=7,
                    help="每隔几天跑一次，默认 7；填 1 就是每天")
    ap.add_argument("--day", type=int, default=0, help="仅 --every-days 7 时生效：0=周日 … 6=周六")
    ap.add_argument("--time", default="03:00", help="HH:MM")
    ap.add_argument("--max-nodes", type=int, default=0)
    ap.add_argument("--rounds", type=int, default=1)
    ap.add_argument("--yes", action="store_true", help="真的写入；不加只打印")
    ap.add_argument("--remove", action="store_true")
    a = ap.parse_args()

    if a.day < 0 or a.day > 6:
        raise SystemExit("--day 只能是 0–6（0=周日）")
    if a.every_days < 1 or a.every_days > 30:
        raise SystemExit("--every-days 只能是 1–30")
    raw_time = a.time.strip()
    try:
        hour, minute = [int(x) for x in raw_time.split(":")]
    except ValueError:
        raise SystemExit("--time 格式是 HH:MM，收到的是 %r" % a.time)

    root = os.path.abspath(a.skill_dir)
    # --max-nodes 0 是「不限」，估流量时按池子里的实际条数算，别写成 0 个节点
    pool_n = 0
    try:
        import json
        with io.open(os.path.join(root, "node-pool.json"), encoding="utf-8") as f:
            pool_n = len(json.load(f).get("nodes") or [])
    except Exception:                                          # noqa: BLE001
        pool_n = 0
    n_nodes = a.max_nodes if a.max_nodes > 0 else (pool_n or 66)
    scope = ("前 %d 个节点" % a.max_nodes) if a.max_nodes > 0 else "全部节点"
    est = n_nodes * 11 * a.rounds

    if a.every_days == 1:
        when = "每天 %02d:%02d" % (hour, minute)
    elif a.every_days == 7:
        when = "每%s %02d:%02d" % (WEEK[a.day], hour, minute)
    else:
        when = "每隔 %d 天 %02d:%02d" % (a.every_days, hour, minute)

    print()
    print("计划：%s 跑一次" % when)
    print("  脚本：%s" % os.path.join(os.path.dirname(os.path.abspath(__file__)), "speedtest.py"))
    print("  范围：%s × %d 轮，约 %d MB" % (scope, a.rounds, est))
    print("  平台：%s" % ("Windows 计划任务（schtasks）" if IS_WIN else "crontab"))
    print()

    if IS_WIN:
        if a.remove:
            win_remove(a.yes)
        else:
            win_create(root, a.day, hour, minute, a.max_nodes, a.rounds, a.yes, a.every_days)
    else:
        nix_install(root, a.day, hour, minute, a.max_nodes, a.rounds, a.yes, a.remove, a.every_days)

    if not a.yes:
        print()
        print("以上只是打印。确认无误后加 --yes 才会写进系统——改你的机器应该你自己点头。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
