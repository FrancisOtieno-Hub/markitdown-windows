#!/usr/bin/env python3
"""End-to-end tests of MarkItDown on synthetic documents.

usage: run_tests.py --data DIR --work DIR -- COMMAND [ARGS...]
  --data  folder made by make_testdata.py (documents + expected.json)
  COMMAND is how to start the program under test (the finished markitdown.exe on Windows).
Prints only file names and PASS/FAIL lines. Exit code 1 if anything failed.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys

failures = []


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + ((" - " + detail) if detail else ""), flush=True)
    if not ok:
        failures.append(name)


def sha(path):
    if not os.path.isfile(path):
        return "missing"
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    args = ap.parse_args()
    cmd = [c for c in args.cmd if c != "--"]
    data, work = args.data, args.work
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    env = dict(os.environ, PYTHONUTF8="1")
    expected = json.load(open(os.path.join(data, "expected.json"), encoding="utf-8"))
    # a copy with spaces and non-English characters in its name (made here, so it works on any system)
    uni = "ripoti ya mwezi \u00e9 \u4e0d.docx"
    shutil.copy(os.path.join(data, "sample.docx"), os.path.join(data, uni))
    originals = {n: sha(os.path.join(data, n)) for n in os.listdir(data)}

    def run(*a):
        p = subprocess.run(cmd + list(a), capture_output=True, env=env, cwd=work)
        return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")

    code, out, err = run("--version")
    check("--version", code == 0 and "markitdown" in (out + err).lower(), (out + err).strip()[:60])

    for ext, want in sorted(expected.items()):
        src = os.path.join(data, "sample" + ext)
        dst = os.path.join(work, "out-" + ext[1:] + ".md")
        code, out, err = run(src, "-o", dst)
        text = open(dst, encoding="utf-8").read() if os.path.isfile(dst) else ""
        missing = [w for w in want if w not in text]
        check("convert " + ext, code == 0 and not missing,
              ("exit %d; missing: %s; %s" % (code, missing, err.strip()[-200:])) if (code or missing) else "")

    dst = os.path.join(work, "matokeo \u00e9 \u4e0d.md")
    code, out, err = run(os.path.join(data, uni), "-o", dst)
    text = open(dst, encoding="utf-8").read() if os.path.isfile(dst) else ""
    check("file names with spaces and non-English characters", code == 0 and "Quarterly Report" in text)

    code, out, err = run(os.path.join(data, "sample.csv"))
    check("result on standard output (no -o)", code == 0 and "| alpha | beta |" in out)

    junk = os.path.join(work, "junk.bin")
    with open(junk, "wb") as f:
        f.write(bytes(range(256)) * 8)
    dst = os.path.join(work, "junk.md")
    code, out, err = run(junk, "-o", dst)
    check("a file it cannot read: error exit, a clear message, no result file",
          code != 0 and ("Could not convert" in err or "not supported" in err.lower()) and not os.path.exists(dst),
          "exit %d" % code)

    code, out, err = run(os.path.join(work, "does-not-exist.docx"), "-o", os.path.join(work, "x.md"))
    check("missing input file: error exit and a clear message",
          code != 0 and ("No such file" in err or "FileNotFound" in err or "cannot find" in err.lower())
          and not os.path.exists(os.path.join(work, "x.md")), "exit %d" % code)

    dst = os.path.join(work, "blank.md")
    code, out, err = run(os.path.join(data, "blank.pdf"), "-o", dst)
    size = os.path.getsize(dst) if os.path.exists(dst) else 0
    check("PDF page without text gives an empty result (no made-up text)", code == 0 and size == 0,
          "exit %d, %d bytes" % (code, size))

    changed = [n for n, h in originals.items() if sha(os.path.join(data, n)) != h]
    check("input files unchanged", not changed, str(changed))

    print("\n%d check(s) failed" % len(failures) if failures else "\nall checks passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
