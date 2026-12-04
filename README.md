# MarkItDown for Windows (unofficial build)

Builds a portable Windows version of [MarkItDown](https://github.com/microsoft/markitdown) (MIT, by Microsoft), which converts Word, PowerPoint, Excel, PDF, web pages and other documents to Markdown text. It needs no installation: `markitdown-window.exe` (a small drag-and-drop window) and `markitdown.exe` (command line) in one folder; no Python to install.

Unofficial: not made or endorsed by Microsoft or by the MarkItDown project. Microsoft is a trademark of the Microsoft group of companies. No logo of the project is used.

## How it is built (GitHub Actions, `.github/workflows/build.yml`)

One Windows job:

1. Makes **synthetic test documents** (invented text) in a separate Python environment (`tests/make_testdata.py`; its packages are pinned in `tests/test-requirements.txt` and are not part of the program).
2. Installs the pinned packages from `packaging/requirements.txt` **with SHA-256 hashes** (`--require-hashes --no-deps`), then `pip check`, and fails if an unwanted package (audio, YouTube, Azure parts) is present.
3. Freezes both programs with PyInstaller (`packaging/md.spec`).
4. Adds the notices (`scripts/collect_notices.py`), then **runs `tests/run_tests.py` against the finished `markitdown.exe`** and **runs the finished window program in its `--selftest` mode** (`gui/md_gui.py`) before zipping. `tests/test_gui.py` tests the window code on Linux under a virtual display (not part of the Windows job).
5. Makes the zip, the sources zip (build recipe plus source packages from PyPI where they exist) and checksums; on a tag push it publishes a release.

## What is different from upstream

- Only the extras for docx, pdf, pptx, xlsx and xls are included. Audio, YouTube and Azure parts are left out (SpeechRecognition ships a GPL-licensed `flac` program; the rest is cloud access), so `--use-docintel` and `--use-cu` do not work.
- No text recognition (OCR) and no support for old `.doc` / `.ppt` files (same as upstream).
- The window never replaces a file: it writes `NAME.EXT.md` (for example `report.docx.md`) next to the original, reserving the name with O_EXCL.

## Make a release (GitHub website only)

1. Open **Actions → Build MarkItDown for Windows → Run workflow** to test a build; download the zip from the run's **Artifacts**.
2. To publish: **Releases → Draft a new release**, type a new tag such as `v1.0.0-beta.1`, choose **Create new tag on publish**, and publish. The workflow attaches the zip, the sources zip and checksums. Tags containing a dash become pre-releases.

## Update a pinned version

- Python packages: every pin in `packaging/requirements.txt` has a SHA-256 hash of the Windows 64-bit / Python 3.12 file. To update, download the new wheels (`pip download --platform win_amd64 --python-version 3.12 --implementation cp --abi cp312 --only-binary=:all: "markitdown[docx,pdf,pptx,xlsx,xls]==NEW"`), read the licences of every package again, and rewrite the list with their hashes. Also change `MD_VERSION` at the top of the workflow.

## Licences

The scripts here are MIT (see `LICENSE`). Everything packaged keeps its own licence; the download contains the texts and a sources file.
