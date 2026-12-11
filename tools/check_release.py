#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# GitHub下载幻镜 · github-download-auto-selector
# Copyright (C) 2026 TechOtakuMeow
# SPDX-License-Identifier: GPL-3.0-or-later

"""发布前对账：GitHub 要发的技能包，必须就是 SkillHub 上过审的那一份。

    python tools/check_release.py --version 1.0.0
    python tools/check_release.py --version 1.0.0 --fix-hint
    python tools/check_release.py --version 2.0.2 --versions-only   # CI 里只验三处版本

做三件事：
  1. 从 releases/submitted/MANIFEST.md 找出该版本送审包的 sha256
  2. 和 dist/ 里技能包的 sha256 比对 —— 不一致就报错，别发
  3. 检查油猴脚本单独资产存在，并打印它的 sha256（供用户增量下载）

技能箱包 = 与 SkillHub 完全一致；油猴脚本单独给一份。这样 SkillHub 用户不必重下整个包。
"""
import argparse
import glob
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_GLOB = "dist/github-download-auto-selector-skill-{0}.zip"
USERSCRIPT = "userscript/github-enhance.user.js"
MANIFEST = os.path.join(os.path.dirname(ROOT), "releases", "submitted", "MANIFEST.md")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def submitted_sha(version):
    """从 MANIFEST 里取该版本最后一次不是「作废」的记录。"""
    if not os.path.exists(MANIFEST):
        return None, None
    hit = None
    for line in open(MANIFEST, encoding="utf-8"):
        if not line.startswith("|") or version not in line or "作废" in line:
            continue
        m = re.search(r"`([0-9a-f]{64})`", line)
        if m:
            hit = (m.group(1), line.strip())
    return hit if hit else (None, None)


def read_versions():
    """三处版本号必须一致：SKILL.md 的 version、speedtest.py 的 VERSION、油猴脚本的 @version。"""
    out = {}
    skill = os.path.join(ROOT, "skill", "SKILL.md")
    if os.path.exists(skill):
        for line in open(skill, encoding="utf-8"):
            if line.startswith("version:"):
                out["SKILL.md"] = line.split(":", 1)[1].strip()
                break
    st = os.path.join(ROOT, "src", "speedtest.py")
    if os.path.exists(st):
        m = re.search(r'^VERSION\s*=\s*"([^"]+)"', open(st, encoding="utf-8").read(), re.M)
        if m:
            out["speedtest.py"] = m.group(1)
    us = os.path.join(ROOT, USERSCRIPT)
    if os.path.exists(us):
        m = re.search(r'^//\s*@version\s+(\S+)', open(us, encoding="utf-8").read(), re.M)
        if m:
            out["油猴脚本"] = m.group(1)
    return out


def read_builtin():
    """油猴脚本里内嵌的内置池地址。脚本要能单独下载使用，所以池子嵌在它自己里。"""
    us = os.path.join(ROOT, USERSCRIPT)
    if not os.path.exists(us):
        return None
    s = open(us, encoding="utf-8").read()
    m = re.search(r"const BUILTIN = \[(.*?)\];", s, re.S)
    if not m:
        return None
    return set(re.findall(r'"(https?://[^"]+)"', m.group(1)))


def read_pool_bases():
    p = os.path.join(ROOT, "src", "node-pool.json")
    if not os.path.exists(p):
        return None
    d = json.load(open(p, encoding="utf-8"))
    return set(n["base"] for n in d.get("nodes", []) if n.get("base"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--versions-only", action="store_true", help="只校验三处版本号一致，不比对技能包")
    a = ap.parse_args()

    ok = True

    # 版本一致性先查：这一步最快，也最容易被忘
    vers = read_versions()
    print("版本号（必须一致）：")
    for k, v in vers.items():
        print("  %-12s %s" % (k, v))
    vals = set(vers.values())
    if len(vals) > 1:
        print("  [FAIL] 三处版本不一致 —— 逐个改成同一个号：SKILL.md 的 version、speedtest.py 的 VERSION、油猴的 @version")
        ok = False
    elif vals and a.version not in vals:
        print("  [FAIL] 命令行的 %s 和文件里的 %s 不一致" % (a.version, list(vals)[0]))
        ok = False
    else:
        print("  [OK]   一致")
    print()

    if a.versions_only:
        return 0 if ok else 1

    # 内置池存在两个地方：node-pool.json（测速读）和脚本里的 BUILTIN（浏览器读）。
    # 脚本要能单独下载使用，所以没法共享一个文件，只能靠这条检查保证同步。
    pool_bases, builtin_bases = read_pool_bases(), read_builtin()
    if pool_bases is not None and builtin_bases is not None:
        print("内置池：")
        if pool_bases == builtin_bases:
            print("  [OK]   node-pool.json 与脚本里的 BUILTIN 一致（%d 条）" % len(pool_bases))
        else:
            print("  [FAIL] 两边不一致")
            miss = sorted(pool_bases - builtin_bases)
            extra = sorted(builtin_bases - pool_bases)
            if miss:
                print("         池里有、脚本没嵌：%s" % ", ".join(miss[:5]))
            if extra:
                print("         脚本嵌了、池里没有：%s" % ", ".join(extra[:5]))
            print("         → 改完 node-pool.json 记得同步脚本的 BUILTIN 数组")
            ok = False
        print()

    pkg = os.path.join(ROOT, SKILL_GLOB.format(a.version))
    if not os.path.exists(pkg):
        print("[缺少] 技能包不存在：%s\n       先跑 python tools/build_skill_package.py" % SKILL_GLOB.format(a.version))
        return 1

    local = sha256(pkg)
    size = os.path.getsize(pkg)
    sub, line = submitted_sha(a.version)

    print("技能包：%s" % os.path.basename(pkg))
    print("  字节：%s" % format(size, ","))
    print("  sha256（本地）：%s" % local)

    if sub is None:
        print("  [注意] MANIFEST 里没有 %s 的送审记录，先上传 SkillHub 再发布" % a.version)
        ok = False
    else:
        print("  sha256（送审）：%s" % sub)
        if sub == local:
            print("  [OK]   与送审快照一致，上传后用这一份做 Release 资产")
        else:
            print("  [FAIL] 和送审那份不一致 —— GitHub 上必须发同一份内容")
            print("         → 要么重跑 pack 后再送审，要么用送审快照：")
            print("           %s" % (line or ""))
            ok = False

    if os.path.exists(os.path.join(ROOT, USERSCRIPT)):
        us = os.path.join(ROOT, USERSCRIPT)
        print("\n浏览器脚本（单独资产，供 SkillHub 用户增量下载）：")
        print("  %s  %s 字节" % (os.path.basename(us), format(os.path.getsize(us), ",")))
        print("  sha256：%s" % sha256(us))
    else:
        print("\n[缺少] 浏览器脚本不存在：%s" % USERSCRIPT)
        ok = False

    patterns = ["dist/github-download-auto-selector-*windows-x64-*.zip",
                "dist/github-download-auto-selector-*-unix.tar.gz"]
    others = sorted(p for pat in patterns for p in glob.glob(os.path.join(ROOT, pat)))
    if others:
        print("\n人用包（只上 GitHub，不进 SkillHub）：")
        for p in others:
            print("  %s  %s 字节  %s" % (os.path.basename(p), format(os.path.getsize(p), ","), sha256(p)[:16] + "…"))

    print()
    print("结论：%s" % ("对得上，可以发" if ok else "先处理上面的问题，别发"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
