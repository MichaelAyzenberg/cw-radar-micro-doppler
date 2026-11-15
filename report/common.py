"""Shared PDF helpers for the report and the status pages (ReportLab, Times New Roman)."""
import hashlib
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image as PILImage  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import Image, KeepTogether, Paragraph, Spacer, Table, TableStyle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures")
EQ = os.path.join(FIG, "eq")
FONT_DIR = "/System/Library/Fonts/Supplemental"

TEAM = {
    "project": "016",
    "course": "Radar Principles, 0510-7204-01, Fall 2026-27",
    "title": "Micro-Doppler Separation Across Distance",
    "subtitle": "Hovering drone vs. stationary reflector in TSMS radar data",
    "students": ["Michael Ayzenberg", "Yakov Danishevsky"],
    "division_done": ("Both partners worked jointly on every part so far: reading and checking the data, the "
                      "analysis code, the interpretation of the results, and the writing."),
    "division_next": "The remaining tasks are also shared equally between the two partners.",
}


def register_fonts():
    faces = {"TNR": "Times New Roman.ttf", "TNR-B": "Times New Roman Bold.ttf",
             "TNR-I": "Times New Roman Italic.ttf", "TNR-BI": "Times New Roman Bold Italic.ttf"}
    for name, fname in faces.items():
        pdfmetrics.registerFont(TTFont(name, os.path.join(FONT_DIR, fname)))
    pdfmetrics.registerFontFamily("TNR", normal="TNR", bold="TNR-B", italic="TNR-I", boldItalic="TNR-BI")


def styles(body=10.0):
    lead = body * 1.2
    base = dict(fontName="TNR", fontSize=body, leading=lead, hyphenationLang="en_US")
    small = dict(fontName="TNR", fontSize=body - 2, leading=(body - 2) * 1.15, hyphenationLang="en_US")
    return {
        "body": ParagraphStyle("body", alignment=TA_JUSTIFY, firstLineIndent=10, **base),
        "body0": ParagraphStyle("body0", alignment=TA_JUSTIFY, **base),
        "abstract": ParagraphStyle("abstract", alignment=TA_JUSTIFY, fontName="TNR-B", fontSize=9, leading=10.6,
                                   firstLineIndent=10, hyphenationLang="en_US", spaceAfter=4),
        "h1": ParagraphStyle("h1", alignment=TA_CENTER, spaceBefore=9, spaceAfter=4, keepWithNext=1, **base),
        "h2": ParagraphStyle("h2", alignment=TA_LEFT, spaceBefore=6, spaceAfter=2, keepWithNext=1, **base),
        "caption": ParagraphStyle("caption", alignment=TA_JUSTIFY, spaceBefore=3, spaceAfter=8, **small),
        "tabcap": ParagraphStyle("tabcap", alignment=TA_CENTER, spaceBefore=6, spaceAfter=3, **small),
        "cell": ParagraphStyle("cell", alignment=TA_CENTER, **small),
        "cellL": ParagraphStyle("cellL", alignment=TA_LEFT, **small),
        "ref": ParagraphStyle("ref", alignment=TA_LEFT, leftIndent=16, firstLineIndent=-16, **small),
        "eqnum": ParagraphStyle("eqnum", alignment=2, **base),
    }


UNITS = r"(dB|dBc|Hz|kHz|GHz|m|ms|s|kg|rpm|rev/s|m/s|samples/s)"


def tidy(text, size=10.0):
    """Smaller, less displaced sub/superscripts and no line break between a number and its unit."""
    text = text.replace("<sub>", '<sub rise="%.1f" size="%.1f">' % (size * 0.2, size * 0.7))
    text = text.replace("<super>", '<super rise="%.1f" size="%.1f">' % (size * 0.38, size * 0.7))
    return re.sub(r"(\d) " + UNITS + r"(?![A-Za-z/])", "\\1\u00a0\\2", text)


def small_caps(text, big=10, small=8):
    out = []
    for word in text.split(" "):
        if word.lower() in ("and", "of", "the", "for") and out:
            out.append('<font size="%s">%s</font>' % (small, word.upper()))
        else:
            out.append('<font size="%s">%s</font><font size="%s">%s</font>' % (big, word[0].upper(), small,
                                                                             word[1:].upper()))
    return " ".join(out)


def equation(tex, number, width, st, fontsize=13):
    """Display equation typeset with matplotlib mathtext (STIX), numbered at the right."""
    os.makedirs(EQ, exist_ok=True)
    path = os.path.join(EQ, "eq_%s.png" % hashlib.md5((tex + str(fontsize)).encode()).hexdigest()[:10])
    if not os.path.exists(path):
        with plt.rc_context({"mathtext.fontset": "stix", "font.family": "STIXGeneral"}):
            fig = plt.figure(figsize=(0.1, 0.1))
            fig.text(0, 0, "$%s$" % tex, fontsize=fontsize)
            fig.savefig(path, dpi=600, bbox_inches="tight", pad_inches=0.01, transparent=True)
            plt.close(fig)
    w_px, h_px = PILImage.open(path).size
    w, h = w_px * 72.0 / 600, h_px * 72.0 / 600
    scale = min(1.0, (width - 26) / w)
    tab = Table([[Image(path, w * scale, h * scale), Paragraph("(%d)" % number, st["eqnum"])]],
                colWidths=[width - 22, 22])
    tab.setStyle(TableStyle([("ALIGN", (0, 0), (0, 0), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                             ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                             ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    return tab


def figure(name, width, caption, st):
    path = os.path.join(FIG, name)
    w_px, h_px = PILImage.open(path).size
    img = Image(path, width, width * h_px / float(w_px))
    img.hAlign = "CENTER"
    return KeepTogether([Spacer(1, 4), img, Paragraph(tidy(caption, 8), st["caption"])])


def rule_table(rows, col_widths, st, header_rows=1, left_cols=()):
    data = []
    for r in rows:
        data.append([Paragraph(tidy(str(c), 8), st["cellL"] if j in left_cols else st["cell"]) for j, c in enumerate(r)])
    tab = Table(data, colWidths=col_widths, repeatRows=header_rows)
    tab.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 0.8, colors.black),
        ("LINEBELOW", (0, header_rows - 1), (-1, header_rows - 1), 0.5, colors.black),
        ("LINEBELOW", (0, -1), (-1, -1), 0.8, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]))
    return tab
