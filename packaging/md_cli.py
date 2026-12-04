"""Entry point of markitdown.exe in the Windows bundle: runs MarkItDown's own command line."""
import multiprocessing
import sys

if __name__ == "__main__":
    multiprocessing.freeze_support()
    from markitdown.__main__ import main

    sys.exit(main())
