"""
CR4 impact analysis - extra check for B4 (optional evidence).

Shows with ReportLab alone why one long shelter-journal note crashes the
PDF *table* layout (PDFTable in modules/core/formats/pdf.py) but not the
*paragraph* layout (PDFList). No Sahana Eden code is run or changed.

Run (macOS, Python 3.9):
    pip3 install "reportlab==4.4.4"     # newest ReportLab that runs on Python 3.9
    python3 reportlab_check.py
"""
import io

import reportlab
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Table
from reportlab.platypus.doctemplate import LayoutError

STYLE = getSampleStyleSheet()["Normal"]
LONG_NOTE = "Long journal note. " * 900  # several pages of text in ONE note


def try_build(label, flowables):
    doc = SimpleDocTemplate(io.BytesIO(), pagesize=A4)
    try:
        doc.build(flowables)
        print("%-48s OK (%d pages)" % (label, doc.page))
    except LayoutError as e:
        print("%-48s LayoutError: %s..." % (label, str(e)[:60]))


print("ReportLab", reportlab.Version)

# 1) Like the trial layout in PDFTable.calc() (pdf.py:1278-1279): automatic column widths
try_build("1. Table, auto widths (like calc() l.1279)",
          [Table([["Date", "Details"],
                  ["2026-12-10", Paragraph(LONG_NOTE, STYLE)]],
                 repeatRows=1)])

# 2) Like PDFTable.presentation() (pdf.py:1456-1463): fixed column widths
try_build("2. Table, fixed widths (like presentation())",
          [Table([["Date", "Details"],
                  ["2026-12-10", Paragraph(LONG_NOTE, STYLE)]],
                 colWidths=[80, 400], repeatRows=1)])

# 3) Control: 300 SHORT notes in a table - a table CAN break between rows
try_build("3. Table, 300 short notes (control)",
          [Table([["Date", "Details"]] +
                 [["2026-12-10", Paragraph("Short note %d" % i, STYLE)] for i in range(300)],
                 colWidths=[80, 400], repeatRows=1)])

# 4) Like PDFList.build() (pdf.py:767-802): label + note as Paragraphs in KeepTogether
try_build("4. Paragraph layout (like PDFList)",
          [KeepTogether([Paragraph("<b>Details:</b>", STYLE),
                         Paragraph(LONG_NOTE, STYLE)])])
