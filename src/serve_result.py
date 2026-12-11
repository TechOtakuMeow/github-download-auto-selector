#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# GitHub下载幻镜 · github-download-auto-selector
# Copyright (C) 2026 TechOtakuMeow
# SPDX-License-Identifier: GPL-3.0-or-later

"""把本机的测速结果开成一个小服务，给浏览器脚本自动取。

只绑 127.0.0.1，只读，不写任何文件（token 除外），不带任何上报。
放在这里而不是塞进 speedtest.py：它只服务于油猴，跟测速本身没关系，
也不该跟着技能包发到 SkillHub 上去。

    python src/serve_result.py            # 默认 8899
    python src/serve_result.py --port 9000
    python src/serve_result.py --show-token
"""
import argparse
import json
import os
import secrets
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

def tool_root():
    """程序数据（config.ini / 池子）所在目录。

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
    """测速结果的固定位置，和 speedtest.py 保持一致（详见那边的注释）。"""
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


def result_path():
    """新位置优先；还没迁移过就读安装目录里的旧文件。"""
    p = os.path.join(result_dir(), "speedtest-result.json")
    if os.path.exists(p):
        return p
    old = os.path.join(tool_root(), "speedtest-result.json")
    if os.path.exists(old):
        return old
    return p


ROOT = tool_root()
RESULT = result_path()
TOKEN_FILE = os.path.join(ROOT, ".serve-token")
URL_FILE = os.path.join(ROOT, ".serve-url.txt")
DEFAULT_PORT = 8899
LOG_PATH = ""


def say(msg=""):
    """后台跑时没有控制台，sys.stdout 可能是 None —— 那就写日志。"""
    try:
        print(msg, flush=True)
    except Exception:                                          # noqa: BLE001
        pass
    if LOG_PATH:
        try:
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                f.write(msg + "\n")
        except Exception:                                      # noqa: BLE001
            pass


def load_token(create=True):
    """token 只生成一次并留在本地：这样服务重启后油猴里配的地址不用改。"""
    try:
        with open(TOKEN_FILE, encoding="utf-8") as f:
            tok = f.read().strip()
        if tok:
            return tok
    except FileNotFoundError:
        pass
    if not create:
        return ""
    tok = secrets.token_urlsafe(16)
    with open(TOKEN_FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write(tok + "\n")
    return tok


def read_result():
    if not os.path.exists(RESULT):
        return None
    with open(RESULT, encoding="utf-8") as f:
        return json.load(f)


class Handler(BaseHTTPRequestHandler):
    server_version = "gh-accel-result/1"

    def log_message(self, fmt, *args):                         # 不往控制台刷每条请求
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if q.get("token", [""])[0] != self.server.token:
            self._send(403, '{"error":"token 不对"}')
            return
        if u.path.rstrip("/") in ("", "/"):
            self._send(200, self._page(), "text/html; charset=utf-8")
            return
        if u.path.rstrip("/") == "/result.json":
            try:
                data = read_result()
            except Exception as e:                             # noqa: BLE001
                self._send(500, json.dumps({"error": "结果文件读不了：%s" % e}, ensure_ascii=False))
                return
            if data is None:
                self._send(404, '{"error":"还没有测速结果，先跑一次测速"}')
                return
            self._send(200, json.dumps(data, ensure_ascii=False))
            return
        self._send(404, '{"error":"没有这个路径"}')

    def _page(self):
        tok = self.server.token
        try:
            d = read_result() or {}
            sm = d.get("summary") or {}
            info = ("%s · T1 %s / T2 %s / T3 %s / T4 %s · %s 秒"
                    % (d.get("measuredAt", "?"), sm.get("t1"), sm.get("t2"),
                       sm.get("t3"), sm.get("t4"), d.get("durationSec", "?")))
        except Exception:                                      # noqa: BLE001
            info = "结果文件读不了"
        url = "http://127.0.0.1:%d/result.json?token=%s" % (self.server.server_port, tok)
        return ("<!doctype html><meta charset=utf-8><title>加速器结果</title>"
                "<body style='font:14px/1.7 system-ui;padding:24px;max-width:720px'>"
                "<h2 style='font-size:16px'>本机测速结果服务正在跑</h2>"
                "<p>%s</p>"
                "<p>把这个地址填进油猴脚本（菜单「🔗 本机结果地址」）：</p>"
                "<p style='word-break:break-all;background:#f6f8fa;padding:10px;border-radius:6px'>"
                "<code>%s</code></p>"
                "<p style='color:#59636e'>前台模式关掉窗口就停了，后台模式用 4-停止服务。地址里的 token 只对本机有效，别发出去。</p>"
                "</body>" % (info, url))


def main():
    ap = argparse.ArgumentParser(description="把测速结果开成本地只读服务，给浏览器脚本用")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--log", default="")
    ap.add_argument("--pid", default="")
    ap.add_argument("--show-token", action="store_true")
    a = ap.parse_args()

    global LOG_PATH
    LOG_PATH = a.log
    tok = load_token()
    if a.show_token:
        print(tok)
        return 0

    port = a.port or DEFAULT_PORT
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError as e:
        say("端口 %d 用不了（%s）。换个端口：--port 9000" % (port, e))
        return 2
    srv.token = tok
    srv.daemon_threads = True

    url = "http://127.0.0.1:%d/result.json?token=%s" % (port, tok)
    with open(URL_FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write(url + "\n")
    if a.pid:
        with open(a.pid, "w", encoding="utf-8", newline="\n") as f:
            f.write(str(os.getpid()) + "\n")

    say("测速结果服务已启动，只监听本机 127.0.0.1:%d（PID %d）" % (port, os.getpid()))
    say("  数据地址：%s" % url)
    say("  网页概览：http://127.0.0.1:%d/?token=%s" % (port, tok))
    if not os.path.exists(RESULT):
        say("  [提示] 还没有测速结果，先跑一次 1-测速")
    say("  后台运行请用 4-停止服务 关掉，别直接删进程。")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        say("已停止。")
    finally:
        srv.server_close()
        for fp in (URL_FILE, a.pid):
            if fp and os.path.exists(fp):
                try:
                    os.remove(fp)
                except OSError:
                    pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
