#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把暂存目录打成 tar.gz，并给 .sh 设 0755、其余 0644。

Windows 的 tar.exe 不保证写权限位，用 Python 的 tarfile 更可控。

    python tools/make_tar.py <stage_dir> <out_file>
"""
import os
import sys
import tarfile

def main():
    if len(sys.argv) != 3:
        raise SystemExit("用法：python tools/make_tar.py <stage_dir> <out_file>")
    stage, out = sys.argv[1], sys.argv[2]
    root = os.path.basename(stage.rstrip("\\/"))

    def filter_mode(ti):
        ti.uid = ti.gid = 0
        ti.uname = ti.gname = "root"
        ti.mode = 0o755 if ti.name.endswith(".sh") or ti.isdir() else 0o644
        return ti

    if os.path.exists(out):
        os.remove(out)
    with tarfile.open(out, "w:gz") as tar:
        tar.add(stage, arcname=root, filter=filter_mode)
    print("tar.gz：%s  %.0f KB" % (out, os.path.getsize(out) / 1024))

if __name__ == "__main__":
    main()
