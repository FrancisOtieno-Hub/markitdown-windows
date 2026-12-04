#!/usr/bin/env python3
"""Tests of the window code (gui/md_gui.py) without a person: needs a display (xvfb on Linux).

usage: test_gui.py --data DIR --work DIR
Uses the source version of the window (it starts packaging/md_cli.py with this Python, so
markitdown must be installed here); the finished window .exe is tested separately with its own
--selftest mode. Prints only file names and PASS/FAIL lines.
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
import time
import tkinter as tk

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gui"))
import md_gui  # noqa: E402

failures = []


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + ((" - " + detail) if detail else ""), flush=True)
    if not ok:
        failures.append(name)


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--work", required=True)
    args = ap.parse_args()
    shutil.rmtree(args.work, ignore_errors=True)
    os.makedirs(args.work)
    expected = json.load(open(os.path.join(args.data, "expected.json"), encoding="utf-8"))

    # ---- pure functions
    d = os.path.join(args.work, "reserve")
    os.makedirs(d)
    src = os.path.join(d, "x.docx")
    open(src, "wb").write(b"original")
    a = md_gui.reserve_output(src)
    open(a, "wb").write(b"mine")
    b = md_gui.reserve_output(src)
    check("reserve_output never reuses a name",
          os.path.basename(a) == "x.docx.md" and os.path.basename(b) == "x.docx (2).md"
          and open(a, "rb").read() == b"mine" and open(src, "rb").read() == b"original",
          "%s / %s" % (os.path.basename(a), os.path.basename(b)))

    # ---- the window
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        print("no display, window tests skipped:", exc)
        sys.exit(1)
    root.withdraw()
    app = md_gui.App(root)

    def pump(seconds):
        end = time.time() + seconds
        while time.time() < end and app.running:
            root.update()
            time.sleep(0.03)
        root.update()

    folder = os.path.join(args.work, "files \u00e9 \u4e0d")
    os.makedirs(folder)
    names = ["sample.docx", "sample.pdf", "sample.xlsx", "sample.pptx", "sample.html"]
    copies = []
    for n in names:
        shutil.copy(os.path.join(args.data, n), os.path.join(folder, n))
        copies.append(os.path.join(folder, n))
    uni = os.path.join(folder, "ripoti \u00e9 \u4e0d.docx")
    shutil.copy(copies[0], uni)
    copies.append(uni)
    open(os.path.join(folder, "old.doc"), "wb").write(b"\xd0\xcf\x11\xe0 old word file")
    before = {c: sha(c) for c in copies}

    # drop simulation: only a queue.Queue is touched by the "drop handler"
    app.drop_queue.put([copies[0], copies[1], folder, copies[0], os.path.join(folder, "old.doc")])
    root.update()
    time.sleep(0.25)
    root.update()
    check("drop queue adds files, skips folders, duplicates and old .doc", app.files == copies[:2], str(len(app.files)))
    check("old .doc is refused with a clear message", "old .doc/.ppt" in app.status.cget("text"))
    app.add_paths(copies[2:])
    check("Add files path list", app.files == copies)

    app.start()
    pump(300)
    check("all files finished", len(app.results) == len(copies) and all(r[2] for r in app.results),
          str([r[2] for r in app.results]))
    check("originals unchanged", all(sha(c) == before[c] for c in copies))
    outs = [os.path.basename(r[1]) for r in app.results]
    check("result names are NAME.EXT.md, so files with the same name but another extension do not mix",
          len(set(outs)) == len(outs) and "sample.docx.md" in outs and "sample.pdf.md" in outs, ", ".join(outs))
    good = True
    for src_, out, ok in app.results:
        ext = os.path.splitext(src_)[1].lower()
        text = open(out, encoding="utf-8").read() if os.path.exists(out) else ""
        miss = [w for w in expected[ext] if w not in text]
        if miss:
            good = False
        print("      %s -> %s  %s" % (os.path.basename(src_), os.path.basename(out), ("missing " + str(miss)) if miss else "ok"))
    check("every result contains the expected text", good)

    # second run: names get (3)... and the first results stay
    old = {r[1]: sha(r[1]) for r in app.results}
    app.start()
    pump(300)
    check("second run adds new files and keeps the first results",
          all(sha(k) == v for k, v in old.items()) and len(app.results) == len(copies)
          and not any(r[1] in old for r in app.results))

    # a PDF without text: not saved, nothing left behind, a clear message
    blank_dir = os.path.join(args.work, "blank")
    os.makedirs(blank_dir)
    blank = os.path.join(blank_dir, "blank.pdf")
    shutil.copy(os.path.join(args.data, "blank.pdf"), blank)
    app.clear()
    app.add_paths([blank])
    app.start()
    pump(120)
    logtext = app.log.get("1.0", "end")
    check("PDF without text: reported, not saved, no empty file left",
          app.results and not app.results[0][2] and os.listdir(blank_dir) == ["blank.pdf"]
          and "No text was found" in logtext, str(os.listdir(blank_dir)))

    # cancel: a stand-in program that writes a partial result and then waits
    slow = os.path.join(args.work, "slow.py")
    with open(slow, "w") as f:
        f.write("import sys, time\n"
                "out = sys.argv[sys.argv.index('-o') + 1]\n"
                "open(out, 'w').write('partial')\n"
                "print('working...', flush=True)\n"
                "time.sleep(120)\n")
    real = md_gui.cli_command
    md_gui.cli_command = lambda: [sys.executable, slow]
    cdir = os.path.join(args.work, "cancel")
    os.makedirs(cdir)
    target = os.path.join(cdir, "doc.docx")
    shutil.copy(os.path.join(args.data, "sample.docx"), target)
    h = sha(target)
    app.clear()
    app.add_paths([target])
    app.start()
    pump(1.5)
    app.cancel()
    pump(30)
    md_gui.cli_command = real
    leftover = [x for x in os.listdir(cdir) if x != "doc.docx"]
    check("cancel stops the work and removes the unfinished result",
          not app.running and app.cancelled and not leftover and sha(target) == h, "leftover: %s" % leftover)

    root.destroy()
    print("\n%d check(s) failed" % len(failures) if failures else "\nall checks passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
