#!/usr/bin/env python3
"""Check the .md files the window program made next to the documents in DIR.

usage: check_outputs.py EXPECTED_JSON DIR
Every document must have a .md result that contains its expected text; no extra .md files.
Prints only file names and PASS/FAIL lines.
"""
import json
import os
import sys


def main():
    expected = json.load(open(sys.argv[1], encoding="utf-8"))
    folder = sys.argv[2]
    names = sorted(os.listdir(folder))
    docs = [n for n in names if not n.lower().endswith(".md")]
    mds = {n: open(os.path.join(folder, n), encoding="utf-8").read() for n in names if n.lower().endswith(".md")}
    bad = 0
    for d in docs:
        ext = os.path.splitext(d)[1].lower()
        want = expected.get(ext)
        if want is None:
            continue
        hit = [m for m, text in mds.items() if all(w in text for w in want)]
        print(("PASS  " if hit else "FAIL  ") + d + " -> " + (hit[0] if hit else "no matching .md"))
        bad += 0 if hit else 1
    if len(mds) != len([d for d in docs if os.path.splitext(d)[1].lower() in expected]):
        print("FAIL  number of .md files (%d) differs from number of documents" % len(mds))
        bad += 1
    print("check_outputs: %s" % ("FAILED" if bad else "passed"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
