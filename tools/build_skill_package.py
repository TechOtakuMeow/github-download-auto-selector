# -*- coding: utf-8 -*-
# GitHub下载幻镜 · github-download-auto-selector
# Copyright (C) 2026 TechOtakuMeow
# SPDX-License-Identifier: GPL-3.0-or-later

"""把 skill/ 与 src/ 里能上架的那部分装配成技能 zip（SkillHub 送审 + 装本机）。

    python tools/build_skill_package.py --version 2.0.2 --out dist
    python tools/build_skill_package.py --version 2.0.2 --out dist --install

GitHub 仓库是完整项目（测速 + 定时任务 + 本地服务 + 浏览器脚本），
SkillHub 只收能过安全审核的子集。子集由下面的清单定义：

    INCLUDE  scripts/speedtest.py —— 只读文件、发 HTTP、写自己的 json
    DATA     config.ini / node-pool.json

不进包的：
    install_schedule.py  直接调 schtasks / crontab，逐文件扫描判高危
    serve_result.py      起本地端口，同样过不了审
    node-pool.user.json  我们自己的池子
    speedtest-result.json / .serve-* / *.log  本机运行期产物

装配完会扫一遍调度命令字面量，命中直接失败。装到本机是**复制**（--install），
装的就是这份发布版。

产出的 zip 顶层目录是 github-download-auto-selector/。
"""
import argparse
import os
import re
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKILL_SRC = os.path.join(ROOT, "skill")
SRC_DIR = os.path.join(ROOT, "src")
NAME = "github-download-auto-selector"

# ---- 上架清单：改这里，别改别处 ----
INCLUDE = ["speedtest.py"]
DATA = ["config.ini", "node-pool.json"]

# 运行期产物与本机凭据，永远不进包
SKIP = {
    "install_schedule.py",
    "serve_result.py",
    "node-pool.user.json",
    "speedtest-result.json",
    "speedtest-result.json.bak",
    "serve.log",
    ".serve-token",
    ".serve-url.txt",
    ".serve.pid",
    ".speedtest-tmp",
    "token_dashboard.html",
    "__pycache__",
    ".DS_Store",
}

LICENSE_SRC = os.path.join(ROOT, "LICENSE.md")


def version_from_skill():
    with open(os.path.join(SKILL_SRC, "SKILL.md"), encoding="utf-8") as f:
        m = re.search(r"^version:\s*(\S+)\s*$", f.read(), re.M)
    return m.group(1) if m else "0.0.0"


def _ignore(_dir, names):
    return [n for n in names if n in SKIP or n.endswith(".pyc")]


def assemble(stage, version):
    """把技能目录拼出来。target = stage/github-download-auto-selector"""
    version = (version or "").lstrip("v")
    target = os.path.join(stage, NAME)
    if os.path.isdir(target):
        shutil.rmtree(target)

    shutil.copytree(SKILL_SRC, target, ignore=_ignore)
    os.makedirs(os.path.join(target, "scripts"), exist_ok=True)

    install_py = os.path.join(SKILL_SRC, "install.py")
    if not os.path.isfile(install_py):
        raise SystemExit("缺少文件: %s" % install_py)
    shutil.copy2(install_py, os.path.join(target, "install.py"))

    for f in INCLUDE:
        src = os.path.join(SRC_DIR, f)
        if not os.path.isfile(src):
            raise SystemExit("src/ 里缺少上架脚本: %s" % f)
        shutil.copy2(src, os.path.join(target, "scripts", f))
    # 数据放技能根：与人用包一致（SKILL.md 里说「改 config.ini」就找得到），
    # tool_root() 从 scripts/ 找不到时会往上一级找，正好落在这一层。
    for f in DATA:
        src = os.path.join(SRC_DIR, f)
        if not os.path.isfile(src):
            raise SystemExit("src/ 里缺少数据文件: %s" % f)
        shutil.copy2(src, os.path.join(target, f))

    # 技能市场按扩展名白名单收文件，无后缀的 LICENSE 会被 400 拒掉，改名成 .txt
    shutil.copy2(LICENSE_SRC, os.path.join(target, "LICENSE.txt"))

    for need in ("SKILL.md", "install.py", "scripts/speedtest.py", "config.ini"):
        if not os.path.isfile(os.path.join(target, *need.split("/"))):
            raise SystemExit("技能目录缺文件: %s" % need)

    # 审核会逐文件扫：调度命令字面量、本机凭据，一个都不能有
    problems = []
    for base, _dirs, files in os.walk(target):
        for f in files:
            text = open(os.path.join(base, f), "rb").read().decode("utf-8", "ignore").lower()
            for w in ("schtasks", "crontab"):
                if w in text:
                    problems.append("%s 含调度命令字面量 %s" % (f, w))
    if problems:
        raise SystemExit("技能包自检未通过：\n  " + "\n  ".join(problems))

    md = open(os.path.join(target, "SKILL.md"), encoding="utf-8").read()
    if version and ("version: %s" % version) not in md:
        print("提示：SKILL.md 里的 version 与 --version %s 不一致" % version)
    return target


def make_zip(target, out_dir, version):
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "%s-skill-%s.zip" % (NAME, version))
    count = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for root, _dirs, files in os.walk(target):
            for f in files:
                full = os.path.join(root, f)
                z.write(full, os.path.relpath(full, os.path.dirname(target)))
                count += 1
    return out, count


def install(target):
    """复制式安装：发版时执行，装的就是刚装配出来的这份。"""
    dst = os.path.join(os.path.expanduser("~"), ".workbuddy", "skills", NAME)
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(target, dst)
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="", help="默认取 skill/SKILL.md 里的 version")
    ap.add_argument("--out", default=os.path.join(ROOT, "dist"))
    ap.add_argument("--install", action="store_true", help="装配完复制安装到 ~/.workbuddy/skills/")
    ap.add_argument("--keep-stage", action="store_true", help="保留 dist/skill 暂存目录（排查用）")
    args = ap.parse_args()

    version = args.version.lstrip("v") or version_from_skill()
    stage = os.path.join(args.out, "skill")
    target = assemble(stage, version)
    out, n = make_zip(target, args.out, version)
    print("技能包：%s（%d 个文件，%.1f KB）" % (out, n, os.path.getsize(out) / 1024))

    if args.install:
        print("已安装到：%s" % install(target))
        print("新开一个会话（或重启客户端）后生效。")

    if not args.keep_stage:
        shutil.rmtree(stage, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
