#!/usr/bin/env python3
"""Build the two one-page status reports.

    .venv/bin/python report/build_status.py

Writes submission/Project016_Status1.pdf and submission/Project016_Status2.pdf.
Edit the text below (or TEAM in common.py) and rerun to update them.
"""
import os
import sys

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TEAM, figure, register_fonts, styles, tidy  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ACCENT = colors.HexColor("#1F5A66")

STATUS = {
    1: {
        "date": "9 December 2026",
        "milestone": "Read the CW data and reproduce one matched pair of spectrograms.",
        "figure": ("fig1_spectrogram_pair.png", 300,
                   "Measured spectrograms of one matched pair at 4 m (recording 001 of each target), same processing "
                   "and colour scale, in dB relative to each recording’s carrier."),
        "done": [
            "<b>Data read and checked.</b> The CW raw files load in Python. Each holds one variable with 16,384 "
            "complex samples (0.25 s at 65,536 samples/s), as the dataset paper states. The drone files are MATLAB "
            "v5 (2023) and the reflector files are v7.3/HDF5 (2025); our loader reads both.",
            "<b>Zero Doppler verified.</b> The stationary reference tone sits at +1,024 Hz in every file checked. "
            "We shift it to 0 Hz in both recordings before any comparison.",
            "<b>Matched pair reproduced.</b> Inspire 2 and corner reflector at 4 m, recording 001 of each, with a "
            "two-sided Hann STFT (2,048 samples, 75% overlap, 32 Hz bins). The reflector shows only the carrier "
            "and a smooth floor. The drone shows steady lines on both sides of the carrier, 10 to 25 dB above the "
            "reflector between 100 and 800 Hz, spaced by about 136 Hz.",
            "<b>Ahead of plan.</b> We fixed the bands (near-zero ±64 Hz, analysis ±1 kHz) and ran all 500 "
            "recordings per target at 4, 10 and 16 m. The median off-zero fraction of the Inspire 2 exceeds the "
            "reflector’s by 15.8, 4.1 and 1.7 dB; the proposal’s criterion is met at all three distances.",
        ],
        "remains": [
            "Decide how much of the small 16 m margin is a real blade signature. The reflector was recorded in a "
            "different session from the drones, so we added a second drone from the drone sessions (Mavic 2 Pro) "
            "as a control. <b>This control is a change to the plan.</b> First results show that about 1 dB of the "
            "16 m margin is a session offset.",
            "Finish the comparison of the measured line spacing and spectral extent with the blade-tip model, "
            "then prepare the slides (6 January) and the final report and code ZIP (21 January).",
        ],
    },
    2: {
        "date": "6 January 2027",
        "milestone": "Complete the distance comparison and interpret the measured signatures.",
        "figure": ("fig3_distance_boxplot.png", 262,
                   "Off-zero energy fraction of all 4,500 recordings. Boxes: 25th to 75th percentile with the median; "
                   "whiskers: 5th to 95th percentile."),
        "done": [
            "<b>Distance comparison complete.</b> 500 recordings per target at 4, 10 and 16 m, same settings "
            "throughout (Hann STFT, 32 Hz bins, near-zero band ±64 Hz, analysis band ±1 kHz). The Inspire 2 median "
            "exceeds the corner reflector’s by 15.8 dB at 4 m, 4.1 dB at 10 m and 1.7 dB at 16 m. The criterion "
            "(drone 25th percentile above reflector 75th percentile) is met at all three distances.",
            "<b>Control added.</b> A Mavic 2 Pro from the drone sessions shows no blade lines at 16 m and still "
            "lies 1.0 dB above the reflector, so about 1 dB of the 16 m margin is a session offset. Against this "
            "control the Inspire 2 leads by 8.5, 4.1 and 0.7 dB. We therefore report 16 m as meeting the criterion "
            "formally and 10 m as the farthest distance with a clearly drone-specific separation.",
            "<b>Robustness.</b> Analysis bands of ±768 and ±512 Hz leave every Inspire 2 verdict unchanged.",
            "<b>Interpretation with the blade-tip model.</b> The lines are spaced by a 136 Hz blade-passage rate "
            "(68 rev/s for two blades). With the 0.1905 m blade and λ = 0.1202 m the model predicts a maximum "
            "Doppler of 1,355 Hz; the measured spectrum ends near 1,400 Hz. Rotor-line power falls by 35 dB per "
            "decade of distance, close to the R<super>−4</super> law.",
            "<b>Unexpected finding.</b> The Inspire 2 also emits or reflects a non-rotor line family at multiples "
            "of 71.4 Hz. It holds about 22% of the off-zero power at 4 and 10 m and does not change the verdicts.",
            "<b>Drafts.</b> The presentation file is submitted with this report; a full draft of the final "
            "report and the reproducible code with a README exist.",
        ],
        "remains": [
            "Rehearse the 7-minute talk.",
            "Final report: proofread, check every number against the code output once more, and submit the PDF "
            "and the code ZIP by 21 January. No further change to the plan is expected.",
        ],
    },
}


def build(n):
    register_fonts()
    st = styles(10.5)
    info = STATUS[n]
    out = os.path.join(ROOT, "submission", "Project016_Status%d.pdf" % n)
    head = ParagraphStyle("head", fontName="TNR-B", fontSize=9, leading=11, textColor=ACCENT)
    title = ParagraphStyle("title", fontName="TNR-B", fontSize=19, leading=22, spaceBefore=6)
    sub = ParagraphStyle("sub", fontName="TNR-I", fontSize=11, leading=14, textColor=colors.HexColor("#444444"))
    sec = ParagraphStyle("sec", fontName="TNR-B", fontSize=10, leading=12, textColor=ACCENT, spaceBefore=7,
                         spaceAfter=2)
    bullet = ParagraphStyle("bullet", parent=st["body0"], leftIndent=11, bulletIndent=1, spaceAfter=2.2)
    label = ParagraphStyle("label", fontName="TNR-B", fontSize=7.5, leading=9, textColor=ACCENT)
    value = ParagraphStyle("value", fontName="TNR", fontSize=11, leading=13)

    S = [Paragraph("RADAR PRINCIPLES / 0510-7204-01 &nbsp;&nbsp;|&nbsp;&nbsp; PART B STATUS REPORT #%d "
                   "&nbsp;&nbsp;|&nbsp;&nbsp; %s" % (n, info["date"].upper()), head),
         Paragraph(TEAM["title"], title), Paragraph(TEAM["subtitle"], sub), Spacer(1, 5)]
    ids = Table([[Paragraph("PROJECT NUMBER", label), Paragraph("STUDENT 1", label), Paragraph("STUDENT 2", label)],
                 [Paragraph(TEAM["project"], value), Paragraph(TEAM["students"][0], value),
                  Paragraph(TEAM["students"][1], value)]], colWidths=[110, 190, 190], hAlign="LEFT")
    ids.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 1),
                             ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    S += [ids, Spacer(1, 4), HRFlowable(width="100%", thickness=0.6, color=ACCENT), Spacer(1, 2)]
    S.append(Paragraph(tidy("<b>Milestone in the proposal:</b> " + info["milestone"], 10.5), st["body0"]))

    S.append(Paragraph("WHAT WAS DONE", sec))
    for item in info["done"]:
        S.append(Paragraph(tidy(item, 10.5), bullet, bulletText="•"))
    name, width, caption = info["figure"]
    S.append(figure(name, width, "Fig. 1.  " + caption, st))
    S.append(Paragraph("WHAT REMAINS", sec))
    for item in info["remains"]:
        S.append(Paragraph(tidy(item, 10.5), bullet, bulletText="•"))
    S.append(Paragraph("DIVISION OF WORK", sec))
    S.append(Paragraph(TEAM["division_done"] + " " + TEAM["division_next"], st["body0"]))

    doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=52, rightMargin=52, topMargin=44, bottomMargin=40,
                            title="Project 016 status report #%d" % n, author=", ".join(TEAM["students"]))
    doc.build(S)
    assert doc.page == 1, "status report #%d runs to %d pages; it must be one page" % (n, doc.page)
    print("wrote %s (1 page)" % os.path.relpath(out, ROOT))


if __name__ == "__main__":
    for number in (1, 2):
        build(number)
