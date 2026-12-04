#!/usr/bin/env python3
"""Make synthetic test documents (invented text only) and expected.json.

usage: make_testdata.py OUTDIR
Needs the TEST packages in tests/test-requirements.txt (python-docx, openpyxl, python-pptx,
reportlab, xlwt). They are used only to make test files and are NOT part of the program.
expected.json maps a file extension to the text that MarkItDown's result must contain.
"""
import json
import os
import sys
import zipfile

import docx
import openpyxl
import pptx
import xlwt
from reportlab.pdfgen import canvas


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    p = lambda name: os.path.join(out, name)  # noqa: E731

    d = docx.Document()
    d.add_heading("Quarterly Report", 1)
    d.add_paragraph("Hello from the synthetic docx. Caf\u00e9 \u00f1 \u4f60\u597d.")
    t = d.add_table(rows=2, cols=2)
    t.cell(0, 0).text, t.cell(0, 1).text = "Item", "Cost"
    t.cell(1, 0).text, t.cell(1, 1).text = "Pens", "42"
    d.save(p("sample.docx"))

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sales"
    ws.append(["Region", "Total"])
    ws.append(["Nairobi", 1234])
    wb.save(p("sample.xlsx"))

    old = xlwt.Workbook()
    sheet = old.add_sheet("Legacy")
    sheet.write(0, 0, "Name")
    sheet.write(0, 1, "Qty")
    sheet.write(1, 0, "Maize")
    sheet.write(1, 1, 7)
    old.save(p("sample.xls"))

    deck = pptx.Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[1])
    slide.shapes.title.text = "Slide Title"
    slide.placeholders[1].text = "Bullet body text"
    deck.save(p("sample.pptx"))

    c = canvas.Canvas(p("sample.pdf"))
    c.drawString(72, 720, "PDF line one synthetic")
    c.drawString(72, 700, "Second line")
    c.save()
    c = canvas.Canvas(p("blank.pdf"))   # a page without any text (like a scan)
    c.showPage()
    c.save()

    with open(p("sample.html"), "w", encoding="utf-8") as f:
        f.write("<html><body><h1>Web Heading</h1><p>Paragraph <b>bold</b></p>"
                "<ul><li>one</li><li>two</li></ul></body></html>")
    with open(p("sample.csv"), "w", encoding="utf-8") as f:
        f.write("alpha,beta\n1,2\n3,4\n")
    with open(p("sample.json"), "w", encoding="utf-8") as f:
        f.write('{"key": [1, 2]}')
    with open(p("sample.txt"), "w", encoding="utf-8") as f:
        f.write("Plain text file\nSecond line Caf\u00e9\n")
    with open(p("sample.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0"?><root><item>alpha item</item></root>')
    with zipfile.ZipFile(p("sample.zip"), "w") as z:
        z.write(p("sample.html"), "inner.html")
        z.write(p("sample.csv"), "inner.csv")
    with zipfile.ZipFile(p("sample.epub"), "w") as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml",
                   '<?xml version="1.0"?><container version="1.0" '
                   'xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>'
                   '<rootfile full-path="content.opf" media-type="application/oebps-package+xml"/>'
                   "</rootfiles></container>")
        z.writestr("content.opf",
                   '<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="2.0" '
                   'unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
                   "<dc:title>Test Book</dc:title><dc:creator>Someone</dc:creator>"
                   '<dc:identifier id="id">x</dc:identifier><dc:language>en</dc:language></metadata>'
                   '<manifest><item id="c1" href="c1.xhtml" media-type="application/xhtml+xml"/></manifest>'
                   '<spine><itemref idref="c1"/></spine></package>')
        z.writestr("c1.xhtml", '<html xmlns="http://www.w3.org/1999/xhtml"><body><h1>Chapter One</h1>'
                               "<p>Epub body text.</p></body></html>")

    expected = {
        ".docx": ["# Quarterly Report", "Hello from the synthetic docx", "Caf\u00e9 \u00f1 \u4f60\u597d", "| Pens | 42 |"],
        ".xlsx": ["## Sales", "| Nairobi | 1234 |"],
        ".xls": ["## Legacy", "| Maize | 7 |"],
        ".pptx": ["# Slide Title", "Bullet body text"],
        ".pdf": ["PDF line one synthetic", "Second line"],
        ".html": ["# Web Heading", "**bold**", "* one"],
        ".csv": ["| alpha | beta |", "| 3 | 4 |"],
        ".json": ['"key"'],
        ".txt": ["Plain text file", "Second line Caf\u00e9"],
        ".xml": ["alpha item"],
        ".zip": ["Web Heading", "alpha"],
        ".epub": ["Test Book", "# Chapter One", "Epub body text."],
    }
    with open(p("expected.json"), "w", encoding="utf-8") as f:
        json.dump(expected, f, ensure_ascii=False, indent=1)
    print("made", len(os.listdir(out)), "files in", out)


if __name__ == "__main__":
    main()
