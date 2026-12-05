MarkItDown for Windows (unofficial build)
=========================================

MarkItDown turns documents (Word, PowerPoint, Excel, PDF, web pages and more) into plain
Markdown text. This is an unofficial Windows build of MarkItDown
(https://github.com/microsoft/markitdown). It is not made or endorsed by Microsoft or by the
MarkItDown project. No installation is needed: unzip and run.

HOW TO USE (window)
  1. Double-click  markitdown-window.exe
  2. Drag your documents onto the window (not onto markitdown.exe), or click "Add files".
  3. Click "Convert".
  Each result is saved next to its original, named after it including the extension:
  report.docx becomes report.docx.md. Your own files are never changed and never replaced.
  Open the .md files with Notepad or any text editor.

HOW TO USE (command line)  (your original files are not changed)
  markitdown.exe is for PowerShell or Command Prompt. Do not drag files onto it: a black
  window flashes and closes, because it only prints the text and nothing is saved.
  To drop files, use markitdown-window.exe.
  .\markitdown.exe report.docx -o report.md
  .\markitdown.exe slides.pptx > slides.md
  .\markitdown.exe --help       (all options)

WHAT IT READS
  Word (.docx), PowerPoint (.pptx), Excel (.xlsx and old .xls), PDF, web pages (.html),
  CSV, JSON, XML, text, EPUB and ZIP files. Older .doc and .ppt files are NOT supported
  (open them in Word or LibreOffice and save as .docx / .pptx first).

WHAT TO KNOW
  * PDFs that are pictures of text (scans) give no text: there is no text recognition (OCR)
    in this build. The window says so and saves nothing for such a file.
  * Pictures inside documents are not described. Layout is simplified: check the result
    before you rely on it, especially tables and PDFs with several columns.
  * Left out on purpose: audio and video files, YouTube, and the cloud options of MarkItDown
    (--use-docintel, --use-cu). They do not work in this build.
  * The window never uses the internet. The command-line program can fetch a web address if
    you give it one instead of a file name (https://...); it does nothing online otherwise.
  * Windows may warn about an unknown publisher (the files are not code-signed). Check the
    SHA-256 on the download page before you click "Run anyway".

LICENSES AND SOURCE
  MarkItDown is MIT-licensed. The other libraries have their own licences: see the
  THIRD-PARTY folder. The "-sources.zip" file next to this download contains the build recipe
  and the source packages of the libraries where they are published.
  (Microsoft is a trademark of the Microsoft group of companies.)
