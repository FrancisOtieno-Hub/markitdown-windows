## MarkItDown for Windows (unofficial build)

A portable Windows build of [MarkItDown](https://github.com/microsoft/markitdown), which converts Word, PowerPoint, Excel, PDF, web pages and other documents to Markdown text. Unzip it and run `markitdown-window.exe`: drag in documents, click **Convert**. The command-line program `markitdown.exe` is in the same folder; it is for PowerShell or Command Prompt, so do not drag files onto it (see `README.txt`). No installation, no Python.

**This is an experimental, unofficial build. It is not made or endorsed by Microsoft or by the MarkItDown project.**

### Downloads

| File | What it is | SHA-256 |
|---|---|---|
| `__ZIP__` | the program (Windows, 64-bit) | `__SHA256__` |
| `__SOURCES_ZIP__` | build recipe and the source packages of the libraries | `__SOURCES_SHA256__` |

### What was tested

For every build, an automatic test on Windows runs the finished `markitdown.exe` on synthetic documents made for the test: Word (.docx), Excel (.xlsx and .xls), PowerPoint (.pptx), PDF, HTML, CSV, JSON, XML, text, ZIP and EPUB. The result must contain the expected text. It also checks a file name with spaces and non-English characters, that input files are not changed, and that an unreadable file, a missing file and a PDF page without text end cleanly with no made-up result. It also runs the finished window program in a built-in self-test mode on the same kinds of files and checks the results.

The window (drag and drop and "Add files") was also tried by hand on a Windows PC, with test files, for Word (.docx), Excel (.xlsx and .xls), PowerPoint (.pptx), PDF, HTML, CSV, JSON, text, XML, ZIP and EPUB, all without errors. Not tested by a person yet: `markitdown.exe` in PowerShell (only the automatic test above covers it). Not tested at all: real-world documents (large, scanned, password-protected or damaged files) and very long documents. Please report what you find.

### What is different from the original

- Python 3.12, MarkItDown __MD__ with the extras for docx, pdf, pptx, xlsx and xls, packed with PyInstaller.
- Not included: audio, YouTube and Azure parts (they need a GPL-licensed program or a cloud account). `--use-docintel` and `--use-cu` do not work.
- No text recognition (OCR): scanned PDFs and pictures give no text. Old `.doc` and `.ppt` files are not supported by MarkItDown.
- The window names results `NAME.EXT.md` (for example `report.docx.md`) next to the original and never replaces an existing file. The command line behaves like the original: `-o` overwrites the file you name.

### Verify your download (PowerShell)

```
Get-FileHash .\__ZIP__ -Algorithm SHA256
```
The result must match the SHA-256 in the table above.

### Windows warnings

The files are not code-signed, so Windows SmartScreen may show a warning. Click **More info**, then **Run anyway**, after checking the SHA-256 above. Antivirus programs sometimes flag programs packed with PyInstaller; the source and the build recipe are public.

### License and source

MarkItDown is MIT-licensed. The libraries it uses have their own licenses (mostly MIT, BSD or Apache-2.0; certifi is MPL-2.0); the license texts are in the `THIRD-PARTY` folder of the download. The sources file contains the build recipe and the source packages of the libraries where they are published on PyPI (a few packages publish only built wheels; they are listed in `NO-SDIST.txt`). Microsoft is a trademark of the Microsoft group of companies.
