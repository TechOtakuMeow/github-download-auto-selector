#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# GitHub下载幻镜 · github-download-auto-selector
# Copyright (C) 2026 TechOtakuMeow
# SPDX-License-Identifier: GPL-3.0-or-later

"""测速：把「现在哪个节点能用、多快」写成 speedtest-result.json。

结果写在固定位置（见 result_dir），同一台机器装几份都共用这一份，和安装目录无关。
只读两个池：内置池 node-pool.json（随包）和用户池 node-pool.user.json（默认没有，用户自己建）。
测速结果不写回池子——池子是静态候选，结果是临时状态，混在一起就分不清哪条是新的。

    python3 scripts/speedtest.py                      # 全量、1 轮（约 700 MB，别随手跑）
    python3 scripts/speedtest.py --max-nodes 20       # 先试 20 个，约 210 MB
    python3 scripts/speedtest.py --filter gh-proxy --rounds 2 --round-mode max

每个节点下载一次完整测试文件（约 10.5 MB），两轮就是约 21 MB。
"""
import argparse
import concurrent.futures
import configparser
from datetime import datetime
import fnmatch
import json
import os
import shutil
import statistics
import sys
import threading
import time
import urllib.error
import urllib.request

CHUNK = 64 * 1024
UA = {"User-Agent": "github-download-auto-selector/speedtest"}

# 版本号写死在这里，测速结果记的就是它。脚本要能独立跑，不依赖 SKILL.md 在不在。
# 改版本时这里和 SKILL.md 的 version 一起改，发布前 check_release.py 会比对，不一致就拦。
VERSION = "2.0.3"


# ---------- 配置 ----------
CONFIG_DEFAULTS = {
    "rounds": 1,
    "round_mode": "avg",
    "give_up_after": 1,
    "concurrency": 8,
    "timeout_sec": 0,
    "probe_times": 2,
    "probe_fail": 1,
    "probe_timeout_sec": 8,
    "stall_sec": 6,
    "speed_limit_kbps": 150,
    "speed_time_sec": 5,
    "sample_mb": 0,
    "min_good": 5,
    "baseline_rank": 1,
    "t1_percent": 50,
    "t4_floor_kbps": 10,
}
# 多轮怎么取一个数：平均值（默认）/ 中位数（偶数次取中间两个的平均）/ 最高值 / 最小值
ROUND_MODES = ("avg", "median", "max", "min")
MODE_LABELS = {"avg": "平均值", "median": "中位数", "max": "最高值", "min": "最小值"}
STR_KEYS = ("round_mode",)
ASSET_DEFAULTS = {
    "repo": "TechOtakuMeow/who-ate-my-rice",
    "pattern": "*-windows-x64-full.zip",
    "fallback_url": "",
}


def tool_root():
    """数据文件（config.ini / 池子）所在目录。

    源码布局是 src/（与脚本同层）；包内布局是脚本目录的上一级
    （脚本在 scripts/ 里，数据放在用户看得见的包根）。两处都认。
    """
    here = os.path.dirname(os.path.abspath(__file__))
    for cand in (here, os.path.dirname(here)):
        if os.path.isfile(os.path.join(cand, "config.ini")):
            return cand
    return here


APP_DIR = "GitHubDownloadAutoSelector"


def result_dir():
    """测速结果放哪：固定位置，跟装在哪无关。

    同一台机器装了几份（技能 + GitHub 包）都读写这一份；换目录、升级都不丢。
        Windows  %USERPROFILE%\\GitHubDownloadAutoSelector\\
        macOS    ~/Library/Application Support/GitHubDownloadAutoSelector/
        Linux    $XDG_DATA_HOME（默认 ~/.local/share）/github-download-auto-selector/
    环境变量 GH_ACCEL_RESULT_DIR 可以覆盖，留给测试和特殊布局。
    """
    override = os.environ.get("GH_ACCEL_RESULT_DIR")
    if override:
        return os.path.abspath(override)
    home = os.path.expanduser("~")
    if os.name == "nt":
        return os.path.join(home, APP_DIR)
    if sys.platform == "darwin":
        return os.path.join(home, "Library", "Application Support", APP_DIR)
    return os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.join(home, ".local", "share"),
                        "github-download-auto-selector")


def resolve_result(root):
    """结果文件路径。新位置没有、安装目录里有时，把旧的搬过来。

    老版本把结果写在安装目录，升级后第一次跑时迁移一次。新位置建不出来
    （只读盘、权限不对）就退回安装目录，别让测速本身失败。
    """
    path = os.path.join(result_dir(), "speedtest-result.json")
    old = os.path.join(root, "speedtest-result.json")
    if os.path.exists(path) or not os.path.exists(old):
        return path
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        shutil.copy2(old, path)
        print("已把测速结果迁到 %s（以后所有安装共用这一份）" % path)
        return path
    except OSError as e:
        print("[!] 结果目录用不了（%s），这次仍写在 %s" % (e, old))
        return old


def load_config(root):
    """读 config.ini。缺文件、缺项、写错类型都不至于让测速跑不起来。"""
    cfg, asset = dict(CONFIG_DEFAULTS), dict(ASSET_DEFAULTS)
    path = os.path.join(root, "config.ini")
    if not os.path.exists(path):
        print("[!] 没找到 config.ini，全用内置默认值（想改参数就照 README 建一个）")
        return cfg, asset
    cp = configparser.ConfigParser(inline_comment_prefixes=(";", "#"))
    try:
        cp.read(path, encoding="utf-8")
    except Exception as e:                                     # noqa: BLE001
        print("[!] config.ini 读不了（%s），全用内置默认值" % e)
        return cfg, asset
    for sec in cp.sections():
        for key, val in cp.items(sec):
            v = val.strip()
            if key in STR_KEYS:
                if key == "round_mode":
                    low = v.lower()
                    if low in ROUND_MODES:
                        cfg[key] = low
                    else:
                        print("[!] config.ini 的 round_mode 只认 avg / median / max / min（%r），用默认值 %s"
                              % (v, CONFIG_DEFAULTS[key]))
                else:
                    cfg[key] = v
            elif key in CONFIG_DEFAULTS:
                try:
                    cfg[key] = int(v)
                except ValueError:
                    print("[!] config.ini 的 %s 不是整数（%r），这项用默认值 %d"
                          % (key, v, CONFIG_DEFAULTS[key]))
            elif key in ASSET_DEFAULTS:
                asset[key] = v
    return cfg, asset


# ---------- 基础 ----------
def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def node_label(base):
    """节点显示名：去掉协议和结尾斜杠，剩下的就是域名。"""
    return base.replace("https://", "", 1).replace("http://", "", 1).rstrip("/")


def dur(sec):
    if sec < 1:
        return "0秒"
    if sec < 60:
        return "%d秒" % round(sec)
    return "%d分%d秒" % (sec // 60, round(sec % 60))


def age_text(iso):
    """把结果的 measuredAt 说成人话，用来说明「上次」是多久前。"""
    try:
        dt = datetime.strptime(iso, "%Y-%m-%dT%H:%M:%S%z")
    except (ValueError, TypeError):
        return "时间未知"
    sec = (datetime.now(dt.tzinfo) - dt).total_seconds()
    if sec < 60:
        return "刚刚"
    mins = int(sec // 60)
    if mins < 60:
        return "%d 分钟前" % mins
    hours = mins // 60
    if hours < 24:
        return "%d 小时前" % hours
    return "%d 天前" % (hours // 24)


def bar(done, total, width=16):
    fill = int(width * done / max(total, 1))
    return "[" + "#" * fill + "-" * (width - fill) + "]"


# ---------- 测速素材 ----------
def resolve_asset(cfg):
    """只走直连 API：经节点拿到的 digest 不可信。"""
    api = "https://api.github.com/repos/%s/releases/latest" % cfg["repo"]
    try:
        req = urllib.request.Request(api, headers=dict(UA, Accept="application/vnd.github+json"))
        with urllib.request.urlopen(req, timeout=15) as r:
            rel = json.loads(r.read().decode("utf-8"))
        for a in rel.get("assets", []):
            name = a.get("name", "")
            if _match(name, cfg.get("pattern", "")):
                return {
                    "url": "https://github.com/%s/releases/download/%s/%s"
                           % (cfg["repo"], rel["tag_name"], name),
                    "name": name,
                    "size": int(a.get("size") or 0),
                    "resolved": True,
                }
    except Exception:                                          # noqa: BLE001
        pass
    fb = cfg.get("fallback_url")
    if fb:
        return {"url": fb, "name": fb.rsplit("/", 1)[-1], "size": 0, "resolved": False}
    raise SystemExit("拿不到测试文件：直连 API 与 fallback_url 都失败")


def note_fallback(target):
    """走的是 fallback_url 时提醒一句，但不拦——直连不通本来就是这个工具的常态。"""
    if target.get("resolved"):
        return
    print("[!] 没解析到最新 release，用的兜底地址，可能过期：%s" % target["url"])


def _match(name, pattern):
    """支持 * 通配。"""
    return fnmatch.fnmatch(name, pattern) if pattern else False


# ---------- 阶段 1：连通性探测 ----------
def probe_once(url, timeout):
    """探一次：Range 拉 1 个字节，能拿到就算通。"""
    req = urllib.request.Request(url, headers=dict(UA, Range="bytes=0-0"))
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if r.status not in (200, 206):
                return {"reachable": False, "error": "probe_http_%d" % r.status, "ttfb_ms": 0}
            r.read(1)
            return {"reachable": True, "error": "", "ttfb_ms": int((time.time() - t0) * 1000)}
    except urllib.error.HTTPError as e:
        return {"reachable": False, "error": "probe_http_%d" % e.code, "ttfb_ms": 0}
    except urllib.error.URLError as e:
        reason = str(getattr(e, "reason", e))
        low = reason.lower()
        tag = "probe_timeout" if "timed out" in low else (
            "probe_dns_fail" if "name or service" in low or "getaddrinfo" in low else "probe_fail")
        return {"reachable": False, "error": tag, "ttfb_ms": 0}
    except Exception as e:                                     # noqa: BLE001
        tag = "probe_timeout" if isinstance(e, TimeoutError) else "probe_" + type(e).__name__.lower()
        return {"reachable": False, "error": tag, "ttfb_ms": 0}


def probe(node, url, timeout, times=1, fail_limit=1):
    """探 times 次，失败累计到 fail_limit 次就判连不上。

    「判活」和「判死」分开看：探几次由 times 定，几次失败算死由 fail_limit 定。
    两次都成才算通（times=2, fail_limit=1），适合对抖动零容忍；
    两次都失败才算死（times=2, fail_limit=2），适合给偶发一次坑的节点留机会。
    连不上的节点每次都要等满超时，times 调大要付这个时间。
    """
    url = node["base"].rstrip("/") + "/" + url if not url.startswith(node["base"]) else url
    times = max(1, times)
    fail_limit = max(1, min(fail_limit, times))
    fails, last_err, ttfb, tries = 0, "", 0, 0
    for _ in range(times):
        tries += 1
        r = probe_once(url, timeout)
        if r["reachable"]:
            ttfb = r["ttfb_ms"]
            continue
        fails += 1
        last_err = r["error"]
        if fails >= fail_limit:
            break
    if fails < fail_limit:
        return {"reachable": True, "error": "", "ttfb_ms": ttfb, "fails": fails, "tries": tries}
    return {"reachable": False, "error": last_err or "probe_fail", "ttfb_ms": 0,
            "fails": fails, "tries": tries}


# ---------- 动态阈值：只跟当前前几名比 ----------
class Gate:
    """边测边记账：已经有 N 个节点正常下完，就把阈值抬到第 N 名的速度。

    目的不是排出完整名次，而是尽早放弃「肯定进不了前 N」的节点——
    剩下的时间只花在可能进榜的节点上。
    """

    def __init__(self, min_good, floor_kbps):
        self.lock = threading.Lock()
        self.top = []                 # 已完成的 ok 速率，降序
        self.min_good = max(1, min_good)
        self.floor = floor_kbps

    def add(self, kbps):
        with self.lock:
            self.top.append(kbps)
            self.top.sort(reverse=True)
            del self.top[self.min_good:]

    def active(self):
        with self.lock:
            return len(self.top) >= self.min_good

    def threshold(self):
        """当前生效的速率线（KB/s）。样本不够时退回默认阈值。"""
        with self.lock:
            if len(self.top) < self.min_good:
                return self.floor
            return max(self.floor, self.top[self.min_good - 1])


# ---------- 阶段 2：下载测速 ----------
def sample_round(url, timeout, limit_kbps, speed_time, sample_bytes, stall_sec, gate=None):
    """下一轮。sample_bytes 为 0 时下完整文件，否则下够这个字节数就收工。

    返回 (结果, 原因, 观测速度 KB/s, ttfb_ms, 实际下载字节数)。
    结果只有 ok / slow / fail 三种。被掐断时也带出观测速度——分级要靠它区分「慢」和「基本传不动」。
    """
    req = urllib.request.Request(url, headers=UA)
    t0 = time.time()
    ttfb = None
    t_first = None      # 收到第一个字节的时刻，速率窗从这里算，不含握手
    got = 0

    def seen():
        if not t_first or got <= 0:
            return 0
        return got / 1024.0 / max(time.time() - t_first, 0.001)

    try:
        # 读超时用 stall_sec：链路上超过这么久没有新数据就断，不硬等全局超时
        with urllib.request.urlopen(req, timeout=max(stall_sec, 2)) as r:
            ctype = (r.headers.get("Content-Type") or "").lower()
            if ctype.startswith("text/") or "html" in ctype:
                # 节点拿错误页凑数时，几千字节的 HTML 会被算成「飞快的节点」
                return ("fail", "html_page", 0, 0, 0)
            while sample_bytes <= 0 or got < sample_bytes:
                chunk = r.read(CHUNK)
                if not chunk:
                    break
                now = time.time()
                if ttfb is None:
                    ttfb = now - t0
                    t_first = now
                    if chunk.lstrip()[:1] == b"<":
                        return ("fail", "html_page", 0, 0, len(chunk))
                got += len(chunk)
                if now - t0 > timeout:
                    return ("fail", "timeout", seen(), 0, got)
                # 够量就收工（sample_bytes 为 0 时不截断，下完为止）
                if sample_bytes > 0 and got >= sample_bytes:
                    break
                # 低速切断：过了观察窗还低于当前阈值就掐。
                # 阈值可能是默认值，也可能是「当前第 N 名」——后者意味着再测下去也进不了榜。
                win = now - t_first
                line = gate.threshold() if gate else limit_kbps
                if win > speed_time and got / win < line * 1024:
                    if gate and gate.active() and line > limit_kbps:
                        return ("slow", "below_top%d_%dkbps" % (gate.min_good, line), seen(), 0, got)
                    return ("slow", "slow_abort", seen(), 0, got)
    except Exception as e:                                     # noqa: BLE001
        msg = str(e).lower()
        if "timed out" in msg:
            # 已经开始收数据又没了动静 → 卡住；一个字节没来 → 连不通
            return ("slow", "stalled", seen(), 0, got) if got else ("fail", "timeout", 0, 0, 0)
        return ("fail", type(e).__name__.lower(), seen(), 0, got)

    total = time.time() - t0
    if got == 0:
        return ("fail", "empty", 0, 0, 0)
    ttfb_s = ttfb if ttfb is not None else total * 0.3
    steady = total - ttfb_s
    if steady <= 0.05:
        steady = total or 0.001
    return ("ok", "", got / 1024.0 / steady, ttfb_s * 1000, got)


def agg(values, mode):
    """多轮合成一个数。

    avg    平均值（默认）
    median 中位数：偶数次取中间两个的平均，奇数次取正中间那个
    max    最高值，偏乐观
    min    最小值，偏保守
    """
    if not values:
        return 0
    if mode == "max":
        return max(values)
    if mode == "min":
        return min(values)
    if mode == "avg":
        return sum(values) / float(len(values))
    return statistics.median(values)


def measure(node, url, timeout, rounds_, limit_kbps, speed_time, sample_bytes, stall_sec,
            gate=None, round_mode="avg", give_up=1):
    url = node["base"].rstrip("/") + "/" + url if not url.startswith(node["base"]) else url
    samples, seen_kbps, last_err, slow_hits = [], [], "", 0
    total_bytes = 0
    bad = 0                      # 失败 + 过慢 的累计轮数
    for _ in range(rounds_):
        kind, reason, kbps, ttfb, nbytes = sample_round(url, timeout, limit_kbps, speed_time,
                                                        sample_bytes, stall_sec, gate)
        total_bytes += nbytes
        if kind == "ok":
            samples.append((kbps, ttfb))
        else:
            last_err = reason
            seen_kbps.append(kbps)
            if kind == "slow":
                slow_hits += 1
            bad += 1
            # 烂到一定次数就别再耗轮次了，用它已经跑出来的速度定级
            if bad >= give_up:
                break
    if not samples:
        # 掐断的节点也要留下它跑出来的速度，分级才知道该算「慢」还是「基本传不动」
        got_kbps = int(round(max(seen_kbps) if seen_kbps else 0))
        if bad and slow_hits == bad:
            why = "slow_under_%dkbps" % limit_kbps if last_err == "slow_abort" else last_err
            return {"status": "slow", "speed_kbps": got_kbps, "ttfb_ms": 0, "error": why,
                    "bytes": total_bytes}
        return {"status": "fail", "speed_kbps": got_kbps, "ttfb_ms": 0,
                "error": last_err or "all_rounds_failed", "bytes": total_bytes}
    got_kbps = int(round(agg([s[0] for s in samples], round_mode)))
    if gate:
        gate.add(got_kbps)                                        # 立刻参评，后面的节点就有线可依
    return {"status": "ok", "speed_kbps": got_kbps,
            "ttfb_ms": int(round(statistics.median([s[1] for s in samples]))),
            "error": "", "bytes": total_bytes}


# ---------- 主流程 ----------
def main():
    ap = argparse.ArgumentParser(description="GitHub 加速节点测速（跨平台）")
    ap.add_argument("--skill-dir", default=tool_root())
    ap.add_argument("--user-pool", default="node-pool.user.json")
    ap.add_argument("--concurrency", type=int, default=0)
    ap.add_argument("--timeout", type=int, default=0)
    ap.add_argument("--probe-timeout", type=int, default=0)
    ap.add_argument("--probe-times", type=int, default=0,
                    help="每个节点探测几次连通性（默认 2）")
    ap.add_argument("--probe-fail", type=int, default=0,
                    help="累计几次探测失败就判连不上（默认 2）")
    ap.add_argument("--speed-limit", type=int, default=0)
    ap.add_argument("--speed-time", type=int, default=0)
    ap.add_argument("--sample-mb", type=int, default=None,
                    help="每个节点最多下多少 MB，0 表示下完整文件（默认）")
    ap.add_argument("--stall", type=int, default=0)
    ap.add_argument("--rounds", type=int, default=0)
    ap.add_argument("--round-mode", default="", choices=("", "avg", "median", "max", "min"),
                    help="多轮取哪个数：avg 平均值 / median 中位数 / max 最高值 / min 最小值")
    ap.add_argument("--give-up-after", type=int, default=0,
                    help="测速时连接失败或过慢累计几轮就判它不可用、不再测（默认 1）")
    ap.add_argument("--max-nodes", type=int, default=0)
    ap.add_argument("--filter", default="")
    ap.add_argument("--min-good", type=int, default=0,
                    help="凑够几个正常下完的节点就把阈值抬到第 N 名（默认 5）")
    ap.add_argument("--yes", action="store_true", help="跳过流量确认（定时任务用）")
    ap.add_argument("--rollback", action="store_true",
                    help="把 speedtest-result.json.bak 还原成正式结果，撤销上一次测速")
    ap.add_argument("--skip-probe", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()

    root = os.path.abspath(a.skill_dir)
    pool_path = os.path.join(root, "node-pool.json")
    pool = load_json(pool_path)
    cfg, asset = load_config(root)

    # 优先级：命令行 > config.ini > 内置默认
    timeout = a.timeout or cfg["timeout_sec"]
    probe_timeout = a.probe_timeout or cfg["probe_timeout_sec"]
    probe_times = max(1, a.probe_times or cfg["probe_times"])
    probe_fail = max(1, min(a.probe_fail or cfg["probe_fail"], probe_times))
    limit_kbps = a.speed_limit or cfg["speed_limit_kbps"]
    speed_time = a.speed_time or cfg["speed_time_sec"]
    sample_mb = cfg["sample_mb"] if a.sample_mb is None else max(0, a.sample_mb)
    sample_bytes = sample_mb * 1048576          # 0 = 下完整文件
    stall_sec = a.stall or cfg["stall_sec"]
    min_good = a.min_good or cfg["min_good"]
    baseline_rank = max(1, cfg["baseline_rank"])
    t1_percent = cfg["t1_percent"]
    t4_floor = cfg["t4_floor_kbps"]
    result_path = resolve_result(root)
    bak_path = result_path + ".bak"

    if a.rollback:
        if not os.path.exists(bak_path):
            raise SystemExit("没有可回滚的备份：%s 不存在（只在自己测过至少两次之后才有）"
                             % os.path.basename(bak_path))
        shutil.copy2(bak_path, result_path)
        old = load_json(result_path)
        sm = old.get("summary") or {}
        print("已回滚到上一次的结果（%s）" % old.get("measuredAt", "时间未知"))
        print("  这份结果：T1 %s / T2 %s / T3 %s / T4 %s，共 %s 个节点"
              % (sm.get("t1"), sm.get("t2"), sm.get("t3"), sm.get("t4"), sm.get("total")))
        print("  浏览器脚本和助手读的就是它。备份文件保留着，再跑一次 --rollback 结果不变。")
        return 0

    # ---- 合并两个池：内置池 + 用户池（用户池默认不存在） ----
    pools = [("内置池", pool_path, pool)]
    user_path = a.user_pool if os.path.isabs(a.user_pool) else os.path.join(root, a.user_pool)
    if os.path.exists(user_path):
        try:
            pools.append(("用户池", user_path, load_json(user_path)))
        except Exception:                                      # noqa: BLE001
            print("跳过读不了的用户池：%s" % user_path)

    seen = set()
    builtin, mine = [], []
    for label, path, data in pools:
        bucket = builtin if label == "内置池" else mine
        for n in data.get("nodes", []):
            base = n.get("base")
            if not base:
                continue
            if n.get("style") == "custom" or base in seen:
                continue
            seen.add(base)
            node = dict(n)
            node["name"] = node_label(base)      # 池里不存 name，显示名就是域名
            bucket.append(node)

    # --filter 对两个池都生效；--max-nodes 只截内置池。
    # 用户池是用户自己信任的节点，通常没几个，永远参与测速——不然会被内置池的排队顺序挤掉。
    pick = lambda xs: [n for n in xs if a.filter.lower() in n["name"].lower()] if a.filter else xs
    builtin, mine = pick(builtin), pick(mine)
    if a.max_nodes > 0:
        builtin = builtin[:a.max_nodes]

    nodes = builtin + mine
    if not nodes:
        raise SystemExit("没有匹配的节点")
    if mine and not a.quiet:
        print("用户池 %d 个节点一并参与测速" % len(mine))

    rounds = a.rounds or cfg["rounds"]
    round_mode = a.round_mode or cfg["round_mode"]
    if round_mode not in ROUND_MODES:
        round_mode = CONFIG_DEFAULTS["round_mode"]
    give_up = max(1, a.give_up_after or cfg["give_up_after"])
    workers = a.concurrency or cfg["concurrency"]

    target = resolve_asset(asset)
    note_fallback(target)

    if not timeout:
        # 卡在阈值上的节点下完整文件需要 size/limit 秒，给 1.2 倍再加 10 秒余量。
        # 写死 45 秒会让「150 KB/s 算合格」和「必须 45 秒下完」直接打架。
        timeout = int(max(60, target["size"] / (limit_kbps * 1024.0) * 1.2 + 10))
    per_mb = sample_bytes / 1048576 if sample_bytes else target["size"] / 1048576
    upper_mb = per_mb * rounds * len(nodes)
    try:
        prev = load_json(result_path) if os.path.exists(result_path) else None
    except Exception:                                          # noqa: BLE001
        prev = None                    # 上次的文件坏了不该挡住这次测速

    sample_desc = ("每节点最多下 %.1f MB" % per_mb) if sample_bytes \
        else ("每个节点下完整文件 %.1f MB" % per_mb)
    print("\n本次参数（想改就编辑 config.ini，命令行参数优先）")
    print("  轮次      %d 轮，取%s" % (rounds, MODE_LABELS[round_mode]))
    print("  并发      %d 个节点同时测" % workers)
    print("  节点      %d 个（内置池 + 用户池）" % len(nodes))
    print("  测试文件  %s  %s" % (target["name"], sample_desc))
    print("  探测      每个节点最多探 %d 次，累计失败 %d 次算连不上" % (probe_times, probe_fail))
    if rounds > 1:
        print("  放弃线    失败或过慢累计 %d 轮就判它不可用，剩下的轮次不再测" % give_up)
    print("  掐断线    低于 %d KB/s 提前放弃；凑够 %d 个正常节点后抬到当前第 %d 名"
          % (limit_kbps, min_good, min_good))
    print("  分级线    第 %d 名速度的 %d%% 以上算 T1，高于 %d KB/s 算 T2"
          % (baseline_rank, t1_percent, limit_kbps))
    print("  理论流量  约 %.0f MB（%d 个节点 × %.1f MB × %d 轮）"
          % (upper_mb, len(nodes), per_mb, rounds))
    print("            这是每个节点都下满的极端值：连不上的根本不下载，慢的提前掐断。")

    if prev:
        print("上次的结果会先备份成 %s；这次觉得不准，跑完会告诉你怎么还原。"
              % os.path.basename(bak_path))

    if not a.yes:
        if not sys.stdin.isatty():
            # 没有可交互的终端就别猜用户想不想跑 —— 一声不吭下几百 MB 是最糟的结果。
            # 定时任务走 --yes，不会到这儿。
            print("\n当前没有可交互的终端，为免误跑直接退出，一个字节都没下。")
            print("  手动跑：双击 1-测速.bat（或 python scripts/speedtest.py），会先问你一句。")
            print("  无人值守：加 --yes 跳过确认。")
            return 0
        print("\n  理论最多消耗约 %.0f MB，实际应小于此。" % upper_mb)
        print("  确认你当前没有使用手机热点或按流量计费的宽带")
        try:
            ans = input("  开始测速？输入 Y 回车；直接回车或其他键取消：").strip().lower()
        except (EOFError, KeyboardInterrupt):
            ans = ""
        if ans not in ("y", "yes", "是"):
            print("\n已取消，什么都没做。")
            return 0

    gate = Gate(min_good, limit_kbps)
    t_start = time.time()

    # ---- 阶段 1 ----
    reached, unreachable, unreason = [], [], {}
    if not a.skip_probe:
        print("\n阶段 1/2  连通性探测：%d 个节点，每个最多探 %d 次，每次只拉 1 个字节"
              % (len(nodes), probe_times))
        t0 = time.time()
        done = 0
        probe_workers = max(workers * 2, 16)
        with concurrent.futures.ThreadPoolExecutor(max_workers=probe_workers) as ex:
            futs = {ex.submit(probe, n, target["url"], probe_timeout, probe_times, probe_fail): n
                    for n in nodes}
            for fut in concurrent.futures.as_completed(futs):
                n = futs[fut]
                r = fut.result()
                done += 1
                if r["reachable"]:
                    reached.append(n)
                else:
                    unreachable.append(n)
                    unreason[n["name"]] = r["error"] or "probe_fail"
                if not a.quiet:
                    if r["reachable"]:
                        note = "%s 通" % n["name"]
                    else:
                        note = "%s 连不上（探 %d 次，失败 %d 次：%s）" % (
                            n["name"], r["tries"], r["fails"], r["error"])
                    print("%s %d/%d %s  %s"
                          % (bar(done, len(nodes)), done, len(nodes), dur(time.time() - t0), note))
        print("探测完成：通 %d，连不上 %d" % (len(reached), len(unreachable)))
        code404 = len([1 for v in unreason.values() if v == "probe_http_404"])
        if not reached and code404 >= 3:
            raise SystemExit(
                "所有节点都返回 404：测试文件多半已经失效（release 被删或 tag 改了）。\n"
                "  文件：%s\n"
                "  改 config.ini 的 [素材] 段（repo / pattern / fallback_url）后重跑。"
                % target["url"])
    else:
        reached = nodes

    # ---- 阶段 2 ----
    results = []
    if reached:
        est = per_mb * rounds * len(reached)
        print("\n阶段 2/2  测速：%d 个节点 × %d 轮，每节点最多下 %.1f MB，理论最多约 %.0f MB"
              % (len(reached), rounds, per_mb, est))
        t0 = time.time()
        done = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(measure, n, target["url"], timeout, rounds,
                              limit_kbps, speed_time, sample_bytes, stall_sec, gate,
                              round_mode, give_up): n for n in reached}
            for fut in concurrent.futures.as_completed(futs):
                n = futs[fut]
                r = fut.result()
                done += 1
                r["name"] = n["name"]
                results.append(r)
                if not a.quiet:
                    print("%s %d/%d %s  %-28s %s"
                          % (bar(done, len(reached)), done, len(reached), dur(time.time() - t0),
                             n["name"],
                             ("OK %d KB/s" % r["speed_kbps"]) if r["status"] == "ok"
                             else ("SLOW 低于 %d KB/s" % limit_kbps) if r["status"] == "slow"
                             else "FAIL " + r["error"]))

    for n in unreachable:
        results.append({"name": n["name"], "status": "unreachable", "speed_kbps": 0,
                        "ttfb_ms": 0, "error": unreason.get(n["name"], "probe_fail")})

    # ---- 四档分级 ----
    # T1 优秀：第一名，以及不低于第一名一半的
    # T2 可用：其余速度高于预设阈值的
    # T3 慢速：低于阈值但仍能连上的
    # T4 不可用：连不上，或速度不到 10 KB/s（基本等于传不动）
    speeds = sorted([r["speed_kbps"] for r in results if r["speed_kbps"] > 0], reverse=True)
    top = speeds[0] if speeds else 0
    base = speeds[min(baseline_rank, len(speeds)) - 1] if speeds else 0
    t1_line = base * t1_percent / 100.0

    def tier_of(r):
        k = r["speed_kbps"]
        if r["status"] == "unreachable" or k < t4_floor:
            return "T4"
        if top > 0 and k >= t1_line:
            return "T1"
        if k > limit_kbps:
            return "T2"
        return "T3"

    for r in results:
        r["tier"] = tier_of(r)

    order = {"T1": 0, "T2": 1, "T3": 2, "T4": 3}
    results.sort(key=lambda r: (order[r["tier"]], -r["speed_kbps"], r["name"]))
    t1 = [r for r in results if r["tier"] == "T1"]
    t2 = [r for r in results if r["tier"] == "T2"]
    t3 = [r for r in results if r["tier"] == "T3"]
    t4 = [r for r in results if r["tier"] == "T4"]

    print("\n=== T1 优秀（基准第 %d 名 %d KB/s，取 %d%%）==="
          % (baseline_rank, base, t1_percent))
    for i, r in enumerate(t1, 1):
        print("%2d. %-28s %6d KB/s  ttfb %5d ms" % (i, r["name"], r["speed_kbps"], r["ttfb_ms"]))
    if not t1:
        print("  （没有）")
    print("\n=== T2 可用（高于 %d KB/s）===" % limit_kbps)
    for i, r in enumerate(t2[:10], 1):
        print("%2d. %-28s %6d KB/s" % (i, r["name"], r["speed_kbps"]))
    if len(t2) > 10:
        print("  …另有 %d 个" % (len(t2) - 10))
    if not t2:
        print("  （没有）")
    print("\n结果：T1 %d / T2 %d / T3 %d / T4 %d"
          % (len(t1), len(t2), len(t3), len(t4)))

    print("\n=== 这几档什么意思 ===")
    print("  T1 优秀    第 %d 名，以及速度不低于它 %d%% 的" % (baseline_rank, t1_percent))
    print("  T2 可用    其余高于 %d KB/s 的" % limit_kbps)
    print("  T3 太慢    低于 %d KB/s 但还能连上，别日常用" % limit_kbps)
    print("  T4 连不上  探测就没通，或速度不到 %d KB/s" % t4_floor)
    print("  这三条线在 config.ini 的 [分级] 段，按你自己的网络调就行。")

    used_mb = sum(r.get("bytes", 0) for r in results) / 1048576.0
    print("\n本次实际下载 %.1f MB（理论最多 %.0f MB）" % (used_mb, upper_mb))

    if prev and prev.get("nodes"):
        best = prev["nodes"][0]              # 结果文件本来就按 T1→T4、速度降序排好
        old_name = node_label(best.get("base", ""))
        old_kbps = int(best.get("kbps") or 0)
        print("\n上次（%s）最好的是 %s，%d KB/s"
              % (age_text(prev.get("measuredAt", "")), old_name, old_kbps))
        now_r = next((r for r in results if r["name"] == old_name), None)
        if now_r and now_r["speed_kbps"] > 0:
            rank = next((i for i, r in enumerate(results, 1) if r["name"] == old_name), 0)
            if rank == 1:
                tail = "仍是最好节点（%s）" % now_r["tier"]
            else:
                tail = "现在排第 %d，处在 %s" % (rank, now_r["tier"])
            if old_kbps > 0:
                pct = (now_r["speed_kbps"] - old_kbps) * 100.0 / old_kbps
                print("  这次同一节点 %d KB/s（%+.0f%%），%s" % (now_r["speed_kbps"], pct, tail))
            else:
                print("  这次同一节点 %d KB/s，%s" % (now_r["speed_kbps"], tail))
        else:
            why = (now_r.get("error") or "没跑出速度") if now_r else "不在本次参与范围"
            print("  这次它没测出来（%s）" % why)

    # ---- 结果文件：唯一产物，skill 与浏览器端都读它 ----
    def brief(r):
        node = next((n for n in nodes if n["name"] == r["name"]), None)
        if not node:
            return None                                        # 查不到 base 的条目宁可不写，别编
        return {
            "base": node["base"],
            "tier": r["tier"],
            "kbps": r["speed_kbps"],
            "ttfb": r["ttfb_ms"],
            "region": node.get("region") or "",
            "error": r.get("error") or "",
        }

    graded = [x for x in (brief(r) for r in results) if x]

    result = {
        "schema": 1,
        "version": VERSION,
        "measuredAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "source": "speedtest.py",
        "testFile": {"url": target["url"], "size": target["size"]},
        "startedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(t_start)),
        "durationSec": int(round(time.time() - t_start)),
        "topKbps": top,
        "t1BaselineKbps": base,
        "t1Percent": t1_percent,
        "thresholdKbps": limit_kbps,
        "summary": {"total": len(graded), "t1": len(t1), "t2": len(t2),
                    "t3": len(t3), "t4": len(t4)},
        "nodes": graded,
    }
    # 覆盖前先留一份备份：只留最近一次，不堆积
    try:
        os.makedirs(os.path.dirname(result_path), exist_ok=True)
    except OSError as e:
        raise SystemExit("结果目录建不了：%s（%s）" % (os.path.dirname(result_path), e))
    had_old = os.path.exists(result_path)
    if had_old:
        shutil.copy2(result_path, bak_path)
    save_json(result_path, result)

    spent = int(round(time.time() - t_start))
    print("\n结果已写入：%s（%d 个节点：T1 %d / T2 %d / T3 %d / T4 %d，耗时 %s）"
          % (result_path, len(graded), len(t1), len(t2), len(t3), len(t4), dur(spent)))
    print("后续选节点、浏览器端导入，都用这一个文件。")
    if had_old:
        print("\n上一次的结果已备份成 %s。" % os.path.basename(bak_path))
        print("  这次的结果不想要，就用它还原（回到上一份，本次结果丢弃）：")
        print("    在测速目录里执行   python scripts/speedtest.py --rollback")
        print("    不想开命令行：把 1-测速.bat 拖进终端窗口，后面补 --rollback 再回车")
        print("    （Linux / macOS 把 python 换成 python3，.bat 换成 .sh）")

    # 凑不够 N 个能用的节点，说明阈值或网络有问题，别让用户自己猜
    if len(t1) + len(t2) < min_good:
        print("\n[!] 可用节点（T1+T2）只有 %d 个，目标是 %d 个。" % (len(t1) + len(t2), min_good))
        print("    可能是网络整体偏慢，也可能是阈值太高。可以试：")
        print("      --speed-limit 80     把掐断线放低，让慢一些的节点也能进榜")
        print("      --stall 10           放宽卡住判定")
        print("    如果直连 GitHub 本身就慢，先解决网络再看节点。")

    return 0


if __name__ == "__main__":
    sys.exit(main())
