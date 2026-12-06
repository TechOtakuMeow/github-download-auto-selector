#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# GitHub下载幻镜 · github-download-auto-selector
# Copyright (C) 2026 TechOtakuMeow
# SPDX-License-Identifier: GPL-3.0-or-later

"""装完先跑这一支：把「能不能用」的前提逐个验一遍，不通的给出下一步。

    python3 scripts/doctor.py

检查：Python 版本、包内文件、节点池结构、直连 GitHub API、测速素材、抽 3 个节点能否连通。
有 ✗ 时退出码 1。
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 提示里用本平台的写法：Windows 直接给 .py，Linux/macOS 给 python3
NEXT = ("python scripts\\speedtest.py --max-nodes 20 --rounds 1"
        if os.name == "nt" else
        "python3 scripts/speedtest.py --max-nodes 20 --rounds 1")
ok_n = bad_n = warn_n = 0


def ok(msg):
    global ok_n
    ok_n += 1
    print("  [OK]   " + msg)


def bad(msg, fix=None):
    global bad_n
    bad_n += 1
    print("  [FAIL] " + msg)
    if fix:
        print("         → " + fix)


def warn(msg, fix=None):
    global warn_n
    warn_n += 1
    print("  [注意] " + msg)
    if fix:
        print("         → " + fix)


def head(t):
    print("\n" + t)


def main():
    print("\nGitHub下载幻镜 · 环境自检")
    print("目录：" + ROOT)

    head("1. 运行环境")
    v = sys.version_info
    if v >= (3, 8):
        ok("Python %d.%d.%d" % v[:3])
    else:
        bad("Python %d.%d 太旧" % v[:2], "升到 3.8 以上；Linux 用发行版包管理器，macOS 用 brew install python")

    head("2. 包内文件")
    need = ["node-pool.json", "config.ini", "scripts/speedtest.py"]
    missing = [p for p in need if not os.path.exists(os.path.join(ROOT, p))]
    if missing:
        bad("缺文件：" + ", ".join(missing), "重新解压一遍完整包")
    else:
        kind = "技能包" if os.path.exists(os.path.join(ROOT, "SKILL.md")) else "便携版"
        ok("节点池 / 配置文件 / 脚本都在（%s）" % kind)

    head("3. 节点池")
    tc = None
    pool = None
    try:
        with open(os.path.join(ROOT, "node-pool.json"), encoding="utf-8") as f:
            pool = json.load(f)
        tc = {}                                     # 素材配置已移到 config.ini
        n = len(pool.get("nodes") or [])
        ok("内置池 %d 个节点" % n) if n else bad("内置池是空的", "重新解压完整包")
        # 测速结果不在池子里，单独一个文件；没有它说明还没测过
        res_path = os.path.join(ROOT, "speedtest-result.json")
        if os.path.exists(res_path):
            try:
                res = json.load(open(res_path, encoding="utf-8"))
                sm = res.get("summary") or {}
                if not sm or "measuredAt" not in res:
                    warn("测速结果是旧格式（可能是上一版脚本写的）",
                         "删掉 speedtest-result.json，跑一次测速生成新的")
                else:
                    ok("已有测速结果：可用 %s 个（测于 %s）"
                       % (sm.get("ok"), res.get("measuredAt")))
            except Exception:                                  # noqa: BLE001
                warn("speedtest-result.json 读不了", "删掉它重跑一次测速")
        else:
            warn("还没有任何测速结果", "跑一次：" + NEXT)
    except Exception as e:                                     # noqa: BLE001
        bad("node-pool.json 解析失败：%s" % e, "重新解压完整包")

    head("4. 直连 GitHub")
    if tc:
        api = "https://api.github.com/repos/%s/releases/latest" % tc.get("repo", "")
        try:
            t0 = time.time()
            req = urllib.request.Request(api, headers={"Accept": "application/vnd.github+json"})
            with urllib.request.urlopen(req, timeout=8) as r:
                rel = json.loads(r.read().decode("utf-8"))
            ok("API 可达（%d ms，最新 %s）" % ((time.time() - t0) * 1000, rel.get("tag_name")))
            import fnmatch
            asset = next((a for a in rel.get("assets", [])
                          if fnmatch.fnmatch(a.get("name", ""), tc.get("asset_pattern", ""))), None)
            if asset:
                ok("测速素材：%s  %.1f MB" % (asset["name"], asset["size"] / 1048576))
            else:
                bad("release 里找不到匹配 %s 的资产" % tc.get("asset_pattern"),
                    "改 config.ini 的 [素材] pattern")
        except urllib.error.HTTPError as e:
            warn("直连 API 返回 %d（不影响测速，测速走节点）" % e.code)
        except Exception:                                      # noqa: BLE001
            warn("直连 API 不通（不影响测速，测速走节点）", "如果节点也全失败，先查代理设置")

    head("5. 抽 3 个节点看看现在能不能连")
    if pool and tc:
        for node in (pool.get("nodes") or [])[:3]:
            url = node["base"] + "https://github.com/%s/releases/download/v0/v0.zip" % tc.get("repo", "")
            try:
                req = urllib.request.Request(url, headers={"Range": "bytes=0-0"})
                with urllib.request.urlopen(req, timeout=6) as r:
                    ok("%s  可达（HTTP %d）" % (node["name"], r.status))
            except urllib.error.HTTPError as e:
                ok("%s  可达（HTTP %d）" % (node["name"], e.code))
            except Exception as e:                             # noqa: BLE001
                warn("%s  连不上（%s）" % (node["name"], type(e).__name__))
        print("  （只探 3 个，真正的测速会全量跑；这里出现几个失败很正常）")

    print()
    if bad_n == 0 and warn_n == 0:
        print("全部通过。下一步：" + NEXT)
    elif bad_n == 0:
        print("能用，%d 处注意。下一步：%s" % (warn_n, NEXT))
    else:
        print("有 %d 项不通过，先按上面的 → 处理。" % bad_n)
    print()
    return 1 if bad_n else 0


if __name__ == "__main__":
    sys.exit(main())
