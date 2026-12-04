# PyInstaller spec: two programs that share one folder (dist/markitdown-windows):
#   markitdown.exe          the command-line program (console)
#   markitdown-window.exe   the small window (no console); it starts markitdown.exe itself
#
#   pyinstaller packaging/md.spec --noconfirm --distpath dist --workpath build
import os

from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules

here = os.path.dirname(os.path.abspath(SPEC))
cli_script = os.path.join(here, "md_cli.py")
gui_script = os.path.join(here, "..", "gui", "md_gui.py")

# Python's UTF-8 mode, so non-English file names and text work the same everywhere
UTF8 = [("X utf8", None, "OPTION")]

magika_datas, magika_bins, magika_hidden = collect_all("magika")   # its model files

a_cli = Analysis(
    [cli_script],
    pathex=[here],
    datas=magika_datas + collect_data_files("markitdown"),
    binaries=magika_bins,
    hiddenimports=magika_hidden + collect_submodules("markitdown"),
    excludes=["tkinter", "_tkinter", "pytest"],
    noarchive=False,
)
a_gui = Analysis(
    [gui_script],
    excludes=["markitdown", "magika", "numpy", "pandas", "onnxruntime", "lxml", "PIL", "pytest"],
    noarchive=False,
)

MERGE((a_cli, "md_cli", "markitdown"), (a_gui, "md_gui", "markitdown-window"))

pyz_cli = PYZ(a_cli.pure)
pyz_gui = PYZ(a_gui.pure)

exe_cli = EXE(pyz_cli, a_cli.scripts, [], exclude_binaries=True, name="markitdown",
              console=True, upx=False, options=UTF8)
exe_gui = EXE(pyz_gui, a_gui.scripts, [], exclude_binaries=True, name="markitdown-window",
              console=False, upx=False, options=UTF8)

COLLECT(exe_cli, a_cli.binaries, a_cli.datas,
        exe_gui, a_gui.binaries, a_gui.datas,
        strip=False, upx=False, name="markitdown-windows")
