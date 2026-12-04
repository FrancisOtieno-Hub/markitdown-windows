#!/usr/bin/env python3
"""Zip a folder and write a .sha256 file next to the zip.

usage: make_zip.py FOLDER ZIPFILE [TOP_LEVEL_NAME]
The files end up under TOP_LEVEL_NAME/ inside the zip (default: the folder's name).
"""
import hashlib
import os
import sys
import zipfile


def main():
    folder, target = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    top = sys.argv[3] if len(sys.argv) > 3 else os.path.basename(folder)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for root, dirs, files in os.walk(folder):
            dirs.sort()
            for name in sorted(files):
                path = os.path.join(root, name)
                z.write(path, os.path.join(top, os.path.relpath(path, folder)))
    digest = hashlib.sha256(open(target, "rb").read()).hexdigest()
    with open(target + ".sha256", "w", encoding="utf-8") as f:
        f.write("%s  %s\n" % (digest, os.path.basename(target)))
    print("%s  %s (%d KB)" % (digest, os.path.basename(target), os.path.getsize(target) // 1024))


if __name__ == "__main__":
    main()
