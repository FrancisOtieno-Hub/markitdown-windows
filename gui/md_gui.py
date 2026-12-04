#!/usr/bin/env python3
"""A small window for MarkItDown (unofficial Windows build).

Add documents (drag them in, or use "Add files"), press "Convert". Each result is a NEW Markdown
text file next to its original, named after the original including its extension
(report.docx -> report.docx.md), so report.docx and report.pdf never get mixed up.

Safety rules built into this program:
  * Your files are only ever READ. Each result is a new file called NAME.EXT.md (or NAME.EXT (2).md ...).
    The name is reserved with O_EXCL, so an existing file can never be replaced.
  * MarkItDown runs as a separate program (markitdown.exe next to this one); cancelling or
    closing the window stops it and removes the unfinished result file.
  * This window uses no network and writes no log file.
"""
import codecs
import os
import queue
import re
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

FROZEN = getattr(sys, "frozen", False)
APP_DIR = os.path.dirname(os.path.abspath(sys.executable if FROZEN else __file__))
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
# old binary Word / PowerPoint files: MarkItDown cannot read them (it would only guess at text)
UNSUPPORTED = (".doc", ".ppt")
FILETYPES = "*.docx *.pptx *.xlsx *.xls *.pdf *.html *.htm *.csv *.json *.xml *.txt *.epub *.zip *.msg"


# --------------------------------------------------------------------------
# core (no window code in here)
# --------------------------------------------------------------------------
def cli_command():
    """the command that starts MarkItDown"""
    if FROZEN:
        return [os.path.join(APP_DIR, "markitdown.exe" if os.name == "nt" else "markitdown")]
    return [sys.executable, os.path.join(APP_DIR, "..", "packaging", "md_cli.py")]


def reserve_output(input_path):
    """create an empty, brand-new file NAME.EXT.md (or NAME.EXT (2).md, ...) next to the input.
    O_EXCL makes this fail instead of ever touching an existing file."""
    folder, name = os.path.split(os.path.abspath(input_path))
    n = 1
    while True:
        tag = "" if n == 1 else " (%d)" % n
        path = os.path.join(folder, name + tag + ".md")
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o666)
        except FileExistsError:
            n += 1
            continue
        os.close(fd)
        return path


def kill_tree(proc):
    """stop a program and the programs it started"""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True,
                           creationflags=0x08000000)
        else:
            proc.terminate()
    except OSError:
        pass


def run_jobs(jobs, events, handle):
    """Process the jobs one after another. jobs: list of (input, output).
    Events: ("start", i, n, input, output) ("log", text) ("file", i, ok, output) ("all",)
    handle["proc"] is the running program, handle["cancel"] is set by the window."""
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    kwargs = {}
    if os.name == "nt":
        kwargs["creationflags"] = 0x08000000  # CREATE_NO_WINDOW: no black box
    for i, (src, out) in enumerate(jobs):
        if handle.get("cancel"):
            _discard(out)
            events.put(("file", i, False, out))
            continue
        events.put(("start", i, len(jobs), src, out))
        command = cli_command() + [src, "-o", out]
        try:
            proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, env=env, **kwargs)
        except OSError as exc:
            events.put(("log", "Could not start MarkItDown: %s\n" % exc))
            _discard(out)
            events.put(("file", i, False, out))
            continue
        handle["proc"] = proc
        decoder = codecs.getincrementaldecoder("utf-8")("replace")
        while True:
            chunk = proc.stdout.read1(4096)
            if not chunk:
                break
            events.put(("log", decoder.decode(chunk)))
        code = proc.wait()
        size = os.path.getsize(out) if os.path.exists(out) else 0
        ok = code == 0 and size > 0 and not handle.get("cancel")
        if code == 0 and size == 0 and not handle.get("cancel"):
            events.put(("log", "No text was found in this file. (Scanned pages and pictures of text "
                               "cannot be read: this program does no text recognition.)\n"))
        if not ok:
            _discard(out)   # only the file this program created for this job
        events.put(("file", i, ok, out))
    handle["proc"] = None
    events.put(("all",))


def _discard(path):
    try:
        if os.path.exists(path):
            os.remove(path)
    except OSError:
        pass


# --------------------------------------------------------------------------
# file drop on Windows (Tk has no built-in support for dropping files)
# --------------------------------------------------------------------------
def enable_file_drop(root, sink):
    """Let Explorer drop files on the window. Returns True if hooked.
    Windows only; any failure just returns False (the Add files button still works).

    The Windows message handler runs while Tk's main loop has Python's lock
    released, so it must NOT call any Tk function (that aborts Python).
    It only puts the dropped paths into `sink`, a queue.Queue; the window's
    timer reads that queue."""
    if os.name != "nt":
        return False
    try:
        import ctypes
        from ctypes import wintypes
        root.update_idletasks()
        user32, shell32 = ctypes.windll.user32, ctypes.windll.shell32
        LRESULT = ctypes.c_ssize_t
        WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT,
                                     wintypes.WPARAM, wintypes.LPARAM)
        user32.SetWindowLongPtrW.restype = ctypes.c_void_p
        user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p]
        user32.CallWindowProcW.restype = LRESULT
        user32.CallWindowProcW.argtypes = [ctypes.c_void_p, wintypes.HWND, wintypes.UINT,
                                           wintypes.WPARAM, wintypes.LPARAM]
        shell32.DragQueryFileW.restype = wintypes.UINT
        shell32.DragQueryFileW.argtypes = [ctypes.c_void_p, wintypes.UINT, wintypes.LPWSTR, wintypes.UINT]
        shell32.DragFinish.argtypes = [ctypes.c_void_p]
        shell32.DragAcceptFiles.argtypes = [wintypes.HWND, wintypes.BOOL]
        keep = []

        def hook(hwnd):
            previous = [None]

            def proc(h, msg, wparam, lparam):
                if msg == 0x0233:  # WM_DROPFILES
                    paths = []
                    try:
                        n = shell32.DragQueryFileW(wparam, 0xFFFFFFFF, None, 0)
                        for i in range(n):
                            size = shell32.DragQueryFileW(wparam, i, None, 0)
                            buf = ctypes.create_unicode_buffer(size + 1)
                            shell32.DragQueryFileW(wparam, i, buf, size + 1)
                            paths.append(buf.value)
                    except Exception:
                        pass
                    finally:
                        shell32.DragFinish(wparam)
                    sink.put(paths)
                    return 0
                return user32.CallWindowProcW(previous[0], h, msg, wparam, lparam)

            callback_ref = WNDPROC(proc)
            old = user32.SetWindowLongPtrW(hwnd, -4, ctypes.cast(callback_ref, ctypes.c_void_p))
            if not old:
                return False
            previous[0] = old
            keep.append((callback_ref, previous))
            shell32.DragAcceptFiles(hwnd, True)
            return True

        hooked = False
        for text in (root.wm_frame(), hex(root.winfo_id())):
            try:
                hooked = hook(int(text, 16)) or hooked
            except Exception:
                pass
        root._drop_keepalive = keep  # stop Python from freeing the callbacks
        return hooked
    except Exception:
        return False


# --------------------------------------------------------------------------
# the window
# --------------------------------------------------------------------------
class App:
    def __init__(self, root):
        self.root = root
        root.title("MarkItDown window (unofficial Windows build)")
        root.geometry("860x640")
        root.minsize(720, 520)
        self.files = []
        self.events = queue.Queue()      # from the worker thread
        self.drop_queue = queue.Queue()  # filled by the Windows drop handler
        self.handle = {}
        self.running = False
        self.cancelled = False
        self.partial = ""
        self.results = []                # (input, output, ok)
        self.jobs = []
        self.last_output = None
        self._build()
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(100, self._poll)
        if not enable_file_drop(root, self.drop_queue):
            self._say("Drag and drop is not available here. Use the Add files button.")

    # ---- layout
    def _build(self):
        pad = {"padx": 10, "pady": 4}
        ttk.Label(self.root, anchor="center", justify="center", wraplength=800, relief="groove", padding=14,
                  text="Drag documents here, or use Add files.\n"
                       "Your files are never changed. Each result is a Markdown text file saved next to "
                       "its original (report.docx becomes report.docx.md)."
                  ).pack(fill="x", **pad)

        box = ttk.LabelFrame(self.root, text="Files")
        box.pack(fill="both", expand=True, **pad)
        inner = ttk.Frame(box)
        inner.pack(fill="both", expand=True, padx=6, pady=6)
        self.listbox = tk.Listbox(inner, height=7, selectmode="extended", activestyle="none")
        ys = ttk.Scrollbar(inner, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=ys.set)
        ys.pack(side="right", fill="y")
        self.listbox.pack(side="left", fill="both", expand=True)
        self.listbox.bind("<Delete>", lambda e: self.remove_selected())
        buttons = ttk.Frame(box)
        buttons.pack(fill="x", padx=6, pady=(0, 6))
        ttk.Button(buttons, text="Add files\u2026", command=self.pick_files).pack(side="left")
        ttk.Button(buttons, text="Remove selected", command=self.remove_selected).pack(side="left", padx=6)
        ttk.Button(buttons, text="Clear list", command=self.clear).pack(side="left")

        bar = ttk.Frame(self.root)
        bar.pack(fill="x", **pad)
        self.go_btn = ttk.Button(bar, text="Convert", command=self.start)
        self.go_btn.pack(side="left")
        self.cancel_btn = ttk.Button(bar, text="Cancel", command=self.cancel, state="disabled")
        self.cancel_btn.pack(side="left", padx=6)
        self.open_btn = ttk.Button(bar, text="Open folder of last result", command=self.open_folder,
                                   state="disabled")
        self.open_btn.pack(side="right")

        self.progress = ttk.Progressbar(self.root, mode="indeterminate")
        self.progress.pack(fill="x", **pad)
        self.status = ttk.Label(self.root, anchor="w", wraplength=820, justify="left", text="")
        self.status.pack(fill="x", padx=10)

        ttk.Label(self.root, anchor="w", wraplength=820, justify="left", foreground="#555555",
                  text="Reads Word (.docx), PowerPoint (.pptx), Excel (.xlsx, .xls), PDF, web pages (.html), "
                       "CSV, JSON, XML, text, EPUB and ZIP files. Old .doc and .ppt files are not supported. "
                       "Pictures and scanned pages are not read (no text recognition). "
                       "Check the result before you rely on it."
                  ).pack(side="bottom", fill="x", padx=10, pady=(0, 8))
        frame = ttk.LabelFrame(self.root, text="Details")
        frame.pack(fill="both", expand=True, **pad)
        self.log = tk.Text(frame, wrap="word", height=8, state="disabled", font="TkFixedFont")
        ys2 = ttk.Scrollbar(frame, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=ys2.set)
        ys2.pack(side="right", fill="y")
        self.log.pack(fill="both", expand=True)

    # ---- helpers
    def _say(self, message):
        self.status.config(text=message)

    def _append(self, text):
        self.log.config(state="normal")
        self.log.insert("end", text)
        self.log.see("end")
        self.log.config(state="disabled")

    def pick_files(self):
        paths = filedialog.askopenfilenames(
            title="Choose documents",
            filetypes=[("Documents", FILETYPES), ("All files", "*.*")])
        if paths:
            self.add_paths(paths)

    def add_paths(self, paths):
        """add dropped or chosen files (files only, no duplicates, no old .doc/.ppt)"""
        if self.running:
            self._say("Wait until the work is finished, then add more files.")
            return
        added, old = 0, []
        for p in paths:
            p = os.path.abspath(p)
            if not os.path.isfile(p) or p in self.files:
                continue
            if os.path.splitext(p)[1].lower() in UNSUPPORTED:
                old.append(os.path.basename(p))
                continue
            self.files.append(p)
            self.listbox.insert("end", p)
            added += 1
        if old:
            self._say("Not added (old .doc/.ppt format is not supported; save it as .docx/.pptx first): "
                      + ", ".join(old))
        elif paths and not added:
            self._say("Nothing added: drop files (not folders); files already in the list are skipped.")

    def remove_selected(self):
        if self.running:
            return
        for index in reversed(self.listbox.curselection()):
            self.listbox.delete(index)
            del self.files[index]

    def clear(self):
        if self.running:
            return
        self.listbox.delete(0, "end")
        self.files = []

    # ---- running
    def start(self):
        if self.running:
            return
        if not self.files:
            messagebox.showwarning("MarkItDown", "Add at least one file first.")
            return
        jobs = []
        try:
            for src in self.files:
                jobs.append((src, reserve_output(src)))
        except OSError as exc:
            for _src, out in jobs:
                _discard(out)
            messagebox.showerror("MarkItDown",
                                 "Cannot create a result file next to the original:\n%s" % exc)
            return
        self.jobs = jobs
        self.results = []
        self.running, self.cancelled = True, False
        self.partial = ""
        self.handle = {}
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")
        self.go_btn.state(["disabled"])
        self.cancel_btn.state(["!disabled"])
        self.open_btn.state(["disabled"])
        self.progress.start(12)
        self._say("Working\u2026")
        threading.Thread(target=run_jobs, args=(jobs, self.events, self.handle), daemon=True).start()

    def cancel(self):
        if self.running:
            self.cancelled = True
            self.handle["cancel"] = True
            proc = self.handle.get("proc")
            if proc is not None:
                kill_tree(proc)

    def close(self):
        if self.running:
            self.cancel()
            time.sleep(0.3)
        self.root.destroy()

    def open_folder(self):
        if self.last_output and os.path.exists(self.last_output):
            folder = os.path.dirname(self.last_output)
            if os.name == "nt":
                os.startfile(folder)  # noqa: S606  (Windows only)
            else:
                subprocess.Popen(["xdg-open", folder])

    def _feed(self, text):
        """program output: lines go to the log, progress bars (\\r) are dropped"""
        text = ANSI.sub("", text)
        for ch in text:
            if ch == "\n":
                self._append(self.partial + "\n")
                self.partial = ""
            elif ch == "\r":
                self.partial = ""
            else:
                self.partial += ch

    def _finish(self):
        if self.partial.strip():
            self._append(self.partial + "\n")
        self.partial = ""
        self.progress.stop()
        self.running = False
        self.go_btn.state(["!disabled"])
        self.cancel_btn.state(["disabled"])
        done = [r for r in self.results if r[2]]
        if done:
            self.last_output = done[-1][1]
            self.open_btn.state(["!disabled"])
        if self.cancelled:
            self._say("Cancelled. %d file(s) finished before that; unfinished results were removed." % len(done))
        elif len(done) == len(self.results):
            self._say("Done. %d file(s) saved next to the originals (names end in .md)." % len(done))
        else:
            self._say("%d of %d file(s) done; %d did not work (see Details)." %
                      (len(done), len(self.results), len(self.results) - len(done)))

    def _poll(self):
        try:
            while True:
                self.add_paths(self.drop_queue.get_nowait())
        except queue.Empty:
            pass
        try:
            while True:
                event = self.events.get_nowait()
                kind = event[0]
                if kind == "log":
                    self._feed(event[1])
                elif kind == "start":
                    _k, i, n, src, _out = event
                    self._append("\n== File %d of %d: %s\n" % (i + 1, n, src))
                    self._say("Working on file %d of %d: %s" % (i + 1, n, os.path.basename(src)))
                elif kind == "file":
                    _k, i, ok, out = event
                    self.results.append((self.jobs[i][0], out, ok))
                    self._append(("Saved: %s\n" % out) if ok else ("Not saved: %s\n" % self.jobs[i][0]))
                elif kind == "all":
                    self._finish()
        except queue.Empty:
            pass
        self.root.after(100, self._poll)


def selftest(paths):
    """--selftest FILE... : runs the real window code without showing it, for the build's tests.
    One line per file goes to the console and, if MD_SELFTEST_REPORT is set, to that file (the
    window program has no console). Exit code 0 = all files converted, 1 = failure,
    77 = no desktop."""
    lines = []
    try:
        root = tk.Tk()
    except tk.TclError:
        lines.append("no desktop available: skipped")
        _report(lines)
        return 77
    root.withdraw()
    app = App(root)
    app.add_paths(paths)
    app.start()
    deadline = time.time() + 600
    while app.running and time.time() < deadline:
        root.update()
        time.sleep(0.05)
    root.update()
    ok = (not app.running) and bool(app.results) and all(r[2] for r in app.results)
    for src, out, good in app.results:
        lines.append("%s %s -> %s (%d bytes)" % ("OK  " if good else "FAIL", os.path.basename(src),
                                                 os.path.basename(out),
                                                 os.path.getsize(out) if os.path.exists(out) else 0))
    lines.append("selftest: %s" % ("passed" if ok else "FAILED"))
    _report(lines)
    root.destroy()
    return 0 if ok else 1


def _report(lines):
    text = "\n".join(lines) + "\n"
    try:
        print(text, end="")
    except Exception:
        pass
    path = os.environ.get("MD_SELFTEST_REPORT")
    if path:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)


def main():
    if "--check" in sys.argv:  # used by the build: shows no window; the exit code is the result
        # importing tkinter above already proved that _tkinter and its DLLs load;
        # a bare Tcl interpreter proves that the Tcl script library is found
        tk.Tcl().eval("info patchlevel")
        try:
            root = tk.Tk()
        except tk.TclError:
            return 0  # no desktop on this machine (e.g. a build server): cannot test further
        root.withdraw()
        root.update()
        root.destroy()
        return 0
    if "--selftest" in sys.argv:
        return selftest(sys.argv[sys.argv.index("--selftest") + 1:])
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # sharp text
        except Exception:
            pass
    root = tk.Tk()
    try:
        ttk.Style().theme_use("vista" if os.name == "nt" else "clam")
    except tk.TclError:
        pass
    app = App(root)
    app.add_paths([a for a in sys.argv[1:] if not a.startswith("--")])
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
