#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""盯 SkillHub 审核：每分钟查一次最新已上架版本，翻到目标版本就算过审。

    python tools/watch_review.py --version 1.0.0 [--minutes 15]

退出码：0 通过 / 1 超时（多半是没过审，要看报告）
"""
import argparse
import json
import time
import urllib.request

SLUG = "github-download-auto-selector"
NS = "indiv-techotakumeow"
URL = "https://api.skillhub.cn/api/v1/skills/%s?namespace=%s" % (SLUG, NS)


def latest():
    req = urllib.request.Request(URL, headers={"Accept": "application/json", "X-SkillHub-Caller": "cli"})
    d = json.loads(urllib.request.urlopen(req, timeout=20).read().decode())
    lv = d.get("latestVersion") or {}
    return lv.get("version"), lv.get("createdAt")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--minutes", type=int, default=15)
    ap.add_argument("--interval", type=int, default=60)
    a = ap.parse_args()

    deadline = time.time() + a.minutes * 60
    n = 0
    while time.time() < deadline:
        n += 1
        try:
            v, ts = latest()
        except Exception as e:
            print("[%02d] 查询失败：%s" % (n, e), flush=True)
        else:
            stamp = time.strftime("%H:%M:%S")
            print("[%02d] %s  最新已上架：%s" % (n, stamp, v), flush=True)
            if v == a.version:
                print("APPROVED %s" % a.version, flush=True)
                return 0
        time.sleep(a.interval)

    print("TIMEOUT 还没看到 %s 上架" % a.version, flush=True)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
