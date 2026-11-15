#!/usr/bin/env python3
"""Build the final report PDF in the IEEE conference layout (US Letter, two columns, Times 10 pt).

    .venv/bin/python report/make_figures.py
    .venv/bin/python report/build_report.py

Writes submission/Project016_Final_Report.pdf. Result numbers in the text are checked against
outputs/distance_summary.csv and outputs/model_check.json before the PDF is written.
"""
import csv
import json
import os
import sys

from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (BaseDocTemplate, Frame, FrameBreak, NextPageTemplate, PageBreak, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TEAM, equation, figure, register_fonts, rule_table, small_caps, styles, tidy  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "submission", "Project016_Final_Report.pdf")

PAGE_W, PAGE_H = letter
SIDE, TOP, BOTTOM = 45.0, 54.0, 72.0
COL, GUTTER = 252.0, 18.0
TITLE_H = 132.0
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII"]


def load_results():
    rows = {int(float(r["distance_m"])): r
            for r in csv.DictReader(open(os.path.join(ROOT, "outputs", "distance_summary.csv")))}
    model = json.load(open(os.path.join(ROOT, "outputs", "model_check.json")))
    return rows, model


def build():
    register_fonts()
    st = styles()
    rows, model = load_results()

    def q(d, prefix, key):
        return float(rows[d]["%s_%s" % (prefix, key)])

    def e6(x):
        return "%.2f" % (x * 1e6)

    T = {"I": "drone", "R": "reference", "M": "control"}
    stat = {(d, k): tuple(q(d, T[k], c) for c in ("q25", "median", "q75")) for d in (4, 10, 16) for k in T}
    # guard the numbers quoted in the prose against the stored results
    import math

    def db(a, b):
        return 10 * math.log10(a / b)

    quoted = {(4, "I", "R"): 15.8, (10, "I", "R"): 4.1, (16, "I", "R"): 1.7, (4, "M", "R"): 7.3,
              (10, "M", "R"): 0.1, (16, "M", "R"): 1.0, (4, "I", "M"): 8.5, (10, "I", "M"): 4.1, (16, "I", "M"): 0.7}
    for (d, a, b), val in quoted.items():
        assert abs(db(stat[(d, a)][1], stat[(d, b)][1]) - val) < 0.06, (d, a, b)
    assert abs(model["model"]["f_max_hz"] - 1355) < 1 and model["blade_passage_hz"]["median"] == 136.0
    assert model["measured_extent_hz_2m"]["value"] == 1400.0

    def met(d, a, b):
        return "yes" if stat[(d, a)][0] > stat[(d, b)][2] else "no"

    S = []
    n_sec = [0]
    n_eq = [0]

    def h1(text):
        S.append(Paragraph("%s. %s" % (ROMAN[n_sec[0]], small_caps(text)), st["h1"]))
        n_sec[0] += 1
        n_sub[0] = 0

    n_sub = [0]

    def h2(text):
        S.append(Paragraph("<i>%s. %s</i>" % ("ABCDEFGH"[n_sub[0]], text), st["h2"]))
        n_sub[0] += 1

    def p(text, first=False):
        S.append(Paragraph(tidy(text), st["body0"] if first else st["body"]))

    def eq(tex):
        n_eq[0] += 1
        S.append(equation(tex, n_eq[0], COL, st))

    # ---------------------------------------------------------------- title block
    title_style = ParagraphStyle("title", fontName="TNR", fontSize=22, leading=25, alignment=TA_CENTER)
    author_style = ParagraphStyle("author", fontName="TNR", fontSize=10, leading=12, alignment=TA_CENTER)
    S.append(Paragraph("Micro-Doppler Separation Across Distance: Hovering Drone Versus "
                       "Stationary Reflector in CW Radar Data", title_style))
    S.append(Spacer(1, 12))
    authors = [[Paragraph("<font size=11>%s</font><br/><i>School of Electrical Engineering</i><br/>"
                          "<i>Tel Aviv University</i><br/>Tel Aviv, Israel" % name, author_style)
                for name in TEAM["students"]]]
    at = Table(authors, colWidths=[200, 200])
    at.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    S.append(at)
    S.append(FrameBreak())
    S.append(NextPageTemplate("later"))

    # ---------------------------------------------------------------- abstract
    S.append(Paragraph(
        "<i>Abstract</i>—A hovering drone has almost no body Doppler, so in a radar it sits next to stationary "
        "clutter; its spinning blades are the cue that tells it apart. We measure how far that cue reaches in the "
        "public TSMS-Drone continuous-wave (CW) radar recordings at 2.495 GHz. For 500 recordings per target at "
        "4, 10 and 16 m we compute the fraction of short-time Fourier transform power between 64 Hz and 1 kHz "
        "from the carrier, and call a distance separated when the drone’s 25th percentile exceeds the corner "
        "reflector’s 75th percentile. A DJI Inspire 2 exceeds the reflector by 15.8 dB at 4 m, 4.1 dB at 10 m and "
        "1.7 dB at 16 m in the median, and meets the criterion at all three distances. A second drone recorded in "
        "the same sessions shows that about 1 dB of the 16 m margin is a session offset and not a blade signature, "
        "so 10 m is the farthest tested distance with a clearly drone-specific separation. A blade-tip model fed "
        "with the measured 136 Hz blade-passage rate predicts a maximum Doppler of 1355 Hz; the measured spectrum "
        "ends near 1400 Hz.", st["abstract"]))
    S.append(Paragraph("<i>Index Terms</i>—micro-Doppler, CW radar, drone detection, short-time Fourier "
                       "transform, rotor blade modulation.", st["abstract"]))

    # ---------------------------------------------------------------- I
    h1("Introduction")
    p("A radar that watches for small drones has to decide whether a return belongs to a drone at all. Range and "
      "radial velocity do not settle this for a hovering drone: its body barely moves along the line of sight, so "
      "its return lies at zero Doppler together with walls, poles and other stationary objects. The rotor blades "
      "keep moving, and their rotation modulates the echo. This micro-Doppler signature [1] is the usual cue for "
      "separating a drone from clutter.", first=True)
    p("The cue is weak. Blades are small and often made of plastic or carbon fibre, and the echo power falls with "
      "the fourth power of range [4]. The practical question is therefore how far the blade signature stays above "
      "what a stationary object produces in the same receiver. We ask it in a narrow, testable form: <i>at which "
      "of the distances 4, 10 and 16 m does the fraction of Doppler energy outside a fixed near-zero band separate "
      "repeated measurements of one hovering drone model from those of a stationary corner reflector?</i>")
    p("We answer with measured data from the Time-Synchronized Multi-Sensor (TSMS) drone dataset [2], [3], using "
      "its CW radar recordings. The contribution is a measured separation at three distances with trial-to-trial "
      "spread, a control that separates the blade signature from differences between recording sessions, and a "
      "comparison of the measured spectrum with a blade-tip Doppler model. All processing code is our own Python "
      "and is described in Section III.")

    # ---------------------------------------------------------------- II
    h1("Signal Model")
    h2("Doppler from a Rotating Blade")
    p("A scatterer with radial velocity <i>v</i><sub>r</sub> shifts a CW carrier of wavelength λ by", first=True)
    eq(r"f_d = \frac{2 v_r}{\lambda}.")
    p("For a rotor with <i>N</i> blades of length <i>L</i> turning at <i>f</i><sub>rot</sub> revolutions per "
      "second, seen from within the rotor plane, a point at radius <i>r</i> on blade <i>k</i> returns the phase "
      "(4π/λ)<i>r</i> cos(2π<i>f</i><sub>rot</sub><i>t</i> + 2π<i>k</i>/<i>N</i>). Integrating along the blades "
      "gives the baseband echo [1]", first=True)
    eq(r"s(t) \propto \sum_{k=0}^{N-1} \int_0^{L} \exp\left\{ j\,\frac{4\pi}{\lambda}\, r \cos\left(2\pi f_{rot} t"
       r" + \frac{2\pi k}{N}\right) \right\} dr .")
    p("Three properties of (2) are used here. The largest instantaneous Doppler comes from the blade tip,", first=True)
    eq(r"v_{tip} = 2\pi L f_{rot}, \qquad f_{max} = \frac{2 v_{tip}}{\lambda} = \frac{4\pi L f_{rot}}{\lambda}.")
    p("The echo of a symmetric rotor repeats every time a blade takes the place of the previous one, so its "
      "spectrum consists of lines at multiples of the blade-passage rate", first=True)
    eq(r"f_{bp} = N f_{rot},")
    p("and these lines occupy roughly ±<i>f</i><sub>max</sub>, which gives about "
      "<i>f</i><sub>max</sub>/<i>f</i><sub>bp</sub> lines on each side of the carrier. The body of a hovering "
      "drone contributes only at <i>f</i><sub>d</sub> ≈ 0, like any stationary object.", first=True)
    h2("Prediction for the Inspire 2")
    p("The dataset’s CW radar transmits at 2.495 GHz [2], so λ = 0.1202 m. The Inspire 2 carries four two-blade "
      "15-inch propellers [6], so <i>N</i> = 2 and <i>L</i> = 0.1905 m. Then (3) gives "
      "<i>f</i><sub>max</sub> = 19.9 <i>f</i><sub>rot</sub>, and with (4) the model predicts about ten "
      "blade-passage lines on each side, whatever the rotor speed. The rotor speed itself is not given in the "
      "dataset. We read it from the measured line spacing and then use (3) to predict where the spectrum should "
      "end, which is a check that does not reuse the same measurement.", first=True)
    p("An independent rough estimate of the hover rotor speed comes from the propeller thrust relation [7]")
    eq(r"T = C_T\, \rho\, f_{rot}^{2}\, D^{4},")
    p("with air density ρ, diameter <i>D</i> = 2<i>L</i> and each rotor carrying a quarter of the weight. For a "
      "mass of 3.44 to 4.25 kg [6] and an assumed thrust coefficient <i>C</i><sub>T</sub> of 0.09 to 0.12, (5) "
      "gives a blade-passage rate of 105 to 135 Hz.", first=True)

    # ---------------------------------------------------------------- III
    h1("Data and Method")
    h2("Dataset")
    p("The TSMS-Drone dataset [2], [3] contains CW radar recordings made with an ADALM-Pluto software-defined "
      "radio. Each recording holds 16,384 complex baseband samples at 65,536 samples/s (0.25 s). The transmitted "
      "tone is offset so that a stationary return appears at 1,024 Hz in baseband. Four drone models hover at "
      "1.5 m height facing the sensors, and a corner reflector serves as a stationary reference. Distances run "
      "from 2 to 30 m in 2 m steps, with 500 recordings per target and distance. The distance is the dataset "
      "label; it is not estimated from the CW signal.", first=True)
    p("We use the Inspire 2 as the drone, the corner reflector as the reference, and the Mavic 2 Pro as a control "
      "(Section III-E). Inspecting the files before processing showed two facts that matter later. The drone "
      "files are MATLAB v5 files created in 2023, while all reflector files are v7.3 (HDF5) files created in "
      "2025, so the reflector was recorded in a different session. In the reflector files the real channel "
      "equals minus the Hilbert transform of the imaginary channel (correlation −0.9999), whereas the drone files "
      "hold two independently quantised channels.")
    h2("Zero-Doppler Reference")
    p("The strongest line of the unshifted spectrum is at +1,024 Hz in every recording used (none of the 4,500 "
      "recordings was rejected). Each recording <i>x</i>[<i>n</i>] is multiplied by "
      "exp(−j2π·1024·<i>n</i>/<i>f</i><sub>s</sub>), which places zero Doppler at 0 Hz for both targets. An "
      "I/Q image of the tone then lies at −2,048 Hz, outside the band analysed.", first=True)
    h2("Short-Time Fourier Transform")
    p("We apply the same two-sided STFT to every recording:", first=True)
    eq(r"X[m,k] = \sum_{n=0}^{M-1} x_c[n+mH]\, w[n]\, e^{-j 2\pi k n / M},")
    p("with a periodic Hann window <i>w</i> [5] of <i>M</i> = 2,048 samples (31.25 ms) and hop <i>H</i> = 512 "
      "(75% overlap). This gives 32 Hz bins and 29 frames per recording. The window is longer than one "
      "blade-passage period (about 7 ms), so individual blade flashes are not resolved in time and the rotor "
      "appears as steady spectral lines, which suits an energy measure. Spectra are shown in dB relative to "
      "the recording’s own carrier bin (dBc), because the receiver uses automatic gain control and absolute "
      "levels are not comparable between recordings.", first=True)
    h2("Off-Zero Energy Fraction and Criterion")
    p("For each recording we compute", first=True)
    eq(r"\eta = \frac{\sum_m \sum_{64 < |f_k| \leq 1000} |X[m,k]|^2}{\sum_m \sum_{|f_k| \leq 1000} |X[m,k]|^2},")
    p("with <i>f</i><sub>k</sub> in Hz. The near-zero band of ±64 Hz is the main lobe of the Hann window (two "
      "bins on each side), so it holds the carrier and nothing else that the window can resolve. The analysis "
      "band of ±1 kHz was fixed after the pilot pair and before the repeated recordings were compared: it "
      "contains most of the visible blade structure and stays clear of the image line. Both bands are identical "
      "for all targets and distances.", first=True)
    p("Following the proposal, a distance is called <i>separated</i> when the middle halves of the two groups do "
      "not overlap:")
    eq(r"Q_{25}(\eta_{drone}) > Q_{75}(\eta_{reference}).")
    p("This describes the tested recordings. It is not a detector with a stated false-alarm rate.", first=True)
    h2("Control and Checks")
    p("Because the reflector comes from another session, a difference in η could reflect the session and not the "
      "target. Three checks address this. (i) The Mavic 2 Pro, a smaller drone recorded in the same sessions as "
      "the Inspire 2, is processed identically; where it shows no blade lines, its margin over the reflector "
      "estimates the session offset. (ii) The comparison is repeated with analysis bands of ±768 and ±512 Hz. "
      "(iii) The median η is computed at all 15 distances (first 100 recordings each) to see the level that "
      "remains where no blade signal is expected. For the model comparison we also compute full-frame spectra "
      "(Hann window over all 16,384 samples, 4 Hz bins) averaged over 500 recordings.", first=True)

    # ---------------------------------------------------------------- IV
    h1("Results")
    h2("Matched Pair at 4 m")
    S.append(figure("fig1_spectrogram_pair.png", COL, "Fig. 1.  Measured spectrograms of one matched pair at 4 m "
                    "(recording 001 of each target), same processing and colour scale. The drone shows steady "
                    "lines on both sides of the carrier; the reflector shows the carrier and a smooth floor.", st))
    p("Fig. 1 shows the first recording of each target at 4 m. The reflector’s energy sits in the carrier line; "
      "away from it the spectrum is a smooth floor that falls from about −64 dBc next to the carrier to −74 dBc "
      "at ±1 kHz. The drone has the same carrier plus lines on both sides, 10 to 25 dB above the reflector "
      "between 100 and 800 Hz and steady over the 0.25 s frame. For this pair η is 8.3·10<super>−5</super> for "
      "the drone and 2.5·10<super>−6</super> for the reflector. Both values are small because the carrier holds "
      "nearly all the power.", first=True)
    h2("Separation Across Distance")
    S.append(figure("fig2_mean_spectra.png", COL, "Fig. 2.  Mean STFT spectra over 500 recordings per target. "
                    "Shaded: near-zero band (±64 Hz). Dashed: analysis band (±1 kHz). The Inspire 2 lines fade "
                    "with distance; the control drone shows lines only at 4 m.", st))
    S.append(Paragraph("TABLE I<br/>" + small_caps("Off-Zero Energy Fraction", 8, 6.5) +
                       " (×10<super>−6</super>, <i>n</i> = 500 per group)", st["tabcap"]))
    t1 = [["Distance", "Target", "<i>Q</i><sub>25</sub>", "Median", "<i>Q</i><sub>75</sub>"]]
    for d in (4, 10, 16):
        for k, label in (("I", "Inspire 2"), ("R", "Corner reflector"), ("M", "Mavic 2 Pro (control)")):
            a, b, c = stat[(d, k)]
            t1.append(["%d m" % d if k == "I" else "", label, e6(a), e6(b), e6(c)])
    S.append(rule_table(t1, [44, 92, 38, 38, 38], st, left_cols=(1,)))
    S.append(Spacer(1, 6))
    S.append(figure("fig3_distance_boxplot.png", COL, "Fig. 3.  Off-zero energy fraction of all recordings. "
                    "Boxes: 25th to 75th percentile with the median; whiskers: 5th to 95th percentile; "
                    "dots: single recordings.", st))
    p("Table I and Fig. 3 give the result for all 4,500 recordings. The reflector stays near "
      "2·10<super>−6</super> at every distance with a narrow spread; this is the receiver’s own off-zero floor. "
      "The Inspire 2 lies 15.8 dB above the reflector at 4 m, 4.1 dB at 10 m and 1.7 dB at 16 m in the median "
      "(Table II). Criterion (8) is met at all three distances, so by the letter of the proposal the farthest "
      "separated distance is 16 m. Fig. 2 shows why the margin shrinks: the blade lines fall towards the floor "
      "while the floor stays where it is.", first=True)
    S.append(Paragraph("TABLE II<br/>" + small_caps("Median Ratios and Criterion", 8, 6.5) +
                       " (<i>Q</i><sub>25</sub> of first &gt; <i>Q</i><sub>75</sub> of second)", st["tabcap"]))
    t2 = [["Distance", "Inspire 2 /<br/>reflector", "Mavic 2 Pro /<br/>reflector", "Inspire 2 /<br/>Mavic 2 Pro"]]
    for d in (4, 10, 16):
        t2.append(["%d m" % d] + ["%.1f dB, %s" % (db(stat[(d, a)][1], stat[(d, b)][1]), met(d, a, b))
                                  for a, b in (("I", "R"), ("M", "R"), ("I", "M"))])
    S.append(rule_table(t2, [44, 69, 69, 69], st))
    S.append(Spacer(1, 6))
    h2("Control Drone and Session Offset")
    p("The control changes the reading of the 16 m result. At 4 m the Mavic 2 Pro has visible blade lines "
      "(Fig. 2) and lies 7.3 dB above the reflector, so the metric responds to a second, smaller drone. At 10 m "
      "its lines are gone and it matches the reflector within 0.1 dB: the two sessions have the same floor "
      "there. At 16 m, however, the Mavic 2 Pro shows no lines and still lies 1.0 dB above the reflector, enough "
      "to meet criterion (8). The reason is visible in Table I: the reflector’s own median drops from "
      "2.05·10<super>−6</super> at 10 m to 1.58·10<super>−6</super> at 16 m, while the control stays at "
      "2.0·10<super>−6</super>. About 1 dB of the 1.7 dB Inspire 2 margin at 16 m is therefore a difference "
      "between sessions.", first=True)
    S.append(figure("fig4_distance_trends.png", COL, "Fig. 4.  Top: median off-zero fraction at all labelled "
                    "distances (first 100 recordings each); dotted lines mark 4, 10 and 16 m. Bottom: mean power "
                    "of the Inspire 2 rotor lines above the far-range floor, compared with the "
                    "<i>R</i><super>−4</super> law.", st))
    p("Fig. 4 (top) supports this. Between 20 and 30 m, where the rotor lines are below the floor, the Inspire 2 "
      "median is still 0.3 to 2.0 dB above the reflector’s (median 1.4 dB), and the Mavic 2 Pro’s is 0.4 to "
      "1.2 dB above it. A margin of 1.7 dB at 16 m cannot be told apart from this offset. Measured against the "
      "control from its own sessions, the Inspire 2 still leads by 0.7 dB at 16 m and meets the criterion, and "
      "weak lines remain visible in its mean spectrum, so a small blade contribution is present; it is not one "
      "we would rely on. At 10 m the Inspire 2 exceeds both the reflector and the control by 4.1 dB.")
    h2("Sensitivity to the Analysis Band")
    p("With analysis bands of ±768 Hz and ±512 Hz the Inspire 2 medians are 16.5 and 17.2 dB above the reflector "
      "at 4 m, 4.5 and 5.2 dB at 10 m, and 1.6 and 1.7 dB at 16 m; the criterion is met in every case. A "
      "narrower band excludes floor bins and slightly raises the margin where blade lines exist. The Mavic 2 Pro "
      "verdicts at 4 and 10 m do not change either; at 16 m its pass turns into a fail at ±512 Hz, as expected "
      "for a margin that is an offset of the floor.", first=True)
    h2("Blade Model Check")
    p("Fig. 5 shows the 4 Hz spectrum at 2 m, where the signature is strongest. Per recording, the blade-passage "
      "rate has a median of 136 Hz (interquartile range 136 to 138 Hz, 1,000 recordings at 2 and 4 m). With "
      "<i>N</i> = 2 this means <i>f</i><sub>rot</sub> = 68 rev/s (4,080 rpm) and "
      "<i>v</i><sub>tip</sub> = 81 m/s, and (3) predicts <i>f</i><sub>max</sub> = 1,355 Hz. In the measurement, "
      "the rotor energy in 100 Hz bands falls to within 6 dB of the floor in the band that starts at 1,400 Hz. "
      "The prediction uses only the line spacing, the blade length and the wavelength, so the agreement within "
      "one 100 Hz step is an independent check. It also rules out reading 136 Hz as the rotation rate itself, "
      "which would put <i>f</i><sub>max</sub> near 2.7 kHz. Table III lists the remaining comparisons: the "
      "rotation rate lies at the upper edge of the thrust estimate from (5), and the rotor-line power falls by "
      "35 dB per decade of distance between 2 and 10 m (Fig. 4, bottom), close to the 40 dB per decade of the "
      "two-way radar equation [4].", first=True)
    S.append(figure("fig5_fine_spectrum.png", COL, "Fig. 5.  Mean full-frame spectra at 2 m (500 recordings, "
                    "4 Hz bins). Dotted: multiples of the 136 Hz blade-passage rate. Dashed: model "
                    "<i>f</i><sub>max</sub> from (3).", st))
    S.append(Paragraph("TABLE III<br/>" + small_caps("Blade Model Versus Measurement", 8, 6.5), st["tabcap"]))
    t3 = [["Quantity", "Measured", "Model"],
          ["Blade-passage rate", "136 Hz (IQR 136–138)", "105–135 Hz from (5), rough"],
          ["Lines per side", "about 10 (1,400/136)", "<i>f</i><sub>max</sub>/<i>f</i><sub>bp</sub> = 10"],
          ["Spectral extent", "about 1,400 Hz", "<i>f</i><sub>max</sub> = 1,355 Hz"],
          ["Fall-off with distance", "−35 dB/decade", "−40 dB/decade"]]
    S.append(rule_table(t3, [78, 84, 90], st, left_cols=(0,)))
    S.append(Spacer(1, 6))
    h2("A Second, Non-Rotor Line Family")
    p("The Inspire 2 recordings also contain narrow lines at multiples of 71.4 Hz (a 14 ms period), visible across "
      "Fig. 5 and, in the data, to beyond 3 kHz. They are not rotor lines: they sit at the same frequency in every recording and "
      "stay sharp at the 35th harmonic, while the rotor lines wander by several hertz. The Mavic 2 Pro has a "
      "similar comb at multiples of 100 Hz, and the reflector has none. We did not identify the cause; a fixed "
      "period suggests the drone’s electronics or its radio link, which operates near the radar carrier, but "
      "that is a hypothesis. For the result it matters only in size: the comb bins hold about 22% of the "
      "Inspire 2 off-zero power at 4 and 10 m, against 12% of the bins, so it adds about 1 dB to η. The 4 and "
      "10 m verdicts do not depend on it. Strictly, η measures all drone-specific off-zero energy, of which "
      "about four fifths is blade micro-Doppler.", first=True)

    # ---------------------------------------------------------------- V
    h1("Discussion and Limitations")
    p("The measured picture agrees with the model. The drone’s extra energy is a set of lines spaced by the "
      "blade-passage rate, it ends where the tip speed says it should, and it falls with distance about as the "
      "radar equation predicts, while the receiver floor does not fall at all. The off-zero fraction therefore "
      "loses about 35 to 40 dB of signal per decade of distance against a fixed floor, which is why a 15.8 dB "
      "margin at 4 m becomes 4.1 dB at 10 m and reaches the floor near 16 m.", first=True)
    p("Several limits apply. (i) The reflector and the drones were recorded in different sessions, and the "
      "reflector files were stored through a different processing path; the control shows that this produces "
      "offsets of about 1 dB, which bounds what can be claimed at 16 m. (ii) The result is for one drone model "
      "in hover at 2.495 GHz. The smaller Mavic 2 Pro already reaches the floor by 10 m. At a shorter wavelength "
      "the same rotor would spread over a wider band according to (3). (iii) Distances are dataset labels. "
      "(iv) The receiver’s automatic gain control makes absolute levels unusable, so everything is relative to "
      "the carrier. (v) The radar height is not stated in [2]; the model assumes a line of sight in the rotor "
      "plane, and a 1 m height offset at 4 m would lower <i>f</i><sub>max</sub> by about 3%. (vi) The thrust "
      "coefficient range in (5) is our assumption, so that row of Table III is an order-of-magnitude check. "
      "(vii) Criterion (8) describes the overlap of two samples; it does not give detection or false-alarm "
      "probabilities.")

    # ---------------------------------------------------------------- VI
    h1("Conclusion")
    p("In the TSMS CW recordings, the fraction of Doppler energy between 64 Hz and 1 kHz separates a hovering "
      "Inspire 2 from a stationary corner reflector at 4, 10 and 16 m by the proposal’s criterion. The margin is "
      "15.8 dB at 4 m and 4.1 dB at 10 m, and both hold against a control drone from the same sessions. At 16 m "
      "the margin is 1.7 dB, of which about 1 dB is a session offset that a control drone without visible blade "
      "lines also shows. We therefore report 16 m as the farthest distance that meets the criterion formally and "
      "10 m as the farthest distance with a clearly drone-specific separation. The signature is explained by a "
      "blade-tip model: lines at multiples of a 136 Hz blade-passage rate that end near the predicted 1,355 Hz. "
      "A natural next step is a longer coherent integration or a line-matched statistic, which uses the known "
      "line structure and should extend the range beyond what a plain energy fraction achieves.", first=True)

    # ---------------------------------------------------------------- references
    S.append(Paragraph(small_caps("References"), st["h1"]))
    refs = [
        "V. C. Chen, F. Li, S.-S. Ho, and H. Wechsler, “Micro-Doppler effect in radar: Phenomenon, model, and "
        "simulation study,” <i>IEEE Trans. Aerosp. Electron. Syst.</i>, vol. 42, no. 1, pp. 2–21, Jan. 2006, "
        "doi: 10.1109/TAES.2006.1603402.",
        "S.-K. Han and Y.-H. Jung, “A Time-Synchronized Multi-Sensor drone dataset acquired from multiple radars "
        "and RF receiver,” <i>Sci. Data</i>, 2026, doi: 10.1038/s41597-026-06802-6.",
        "S.-K. Han and Y.-H. Jung, “Time-Synchronized Multi-Sensor Drone Dataset (TSMS-Drone),” Figshare, "
        "dataset, doi: 10.25452/figshare.plus.30027313.",
        "N. Levanon, <i>Radar Principles</i>. New York, NY, USA: Wiley, 1988.",
        "F. J. Harris, “On the use of windows for harmonic analysis with the discrete Fourier transform,” "
        "<i>Proc. IEEE</i>, vol. 66, no. 1, pp. 51–83, Jan. 1978.",
        "DJI, “Inspire 2: Specs.” [Online]. Available: https://www.dji.com/inspire-2/info",
        "B. W. McCormick, <i>Aerodynamics, Aeronautics, and Flight Mechanics</i>, 2nd ed. New York, NY, USA: "
        "Wiley, 1995.",
        "C. R. Harris <i>et al.</i>, “Array programming with NumPy,” <i>Nature</i>, vol. 585, pp. 357–362, 2020.",
        "P. Virtanen <i>et al.</i>, “SciPy 1.0: Fundamental algorithms for scientific computing in Python,” "
        "<i>Nature Methods</i>, vol. 17, pp. 261–272, 2020.",
        "J. D. Hunter, “Matplotlib: A 2D graphics environment,” <i>Comput. Sci. Eng.</i>, vol. 9, no. 3, "
        "pp. 90–95, 2007.",
        "A. Collette, <i>Python and HDF5</i>. Sebastopol, CA, USA: O’Reilly, 2013.",
    ]
    for i, r in enumerate(refs):
        S.append(Paragraph("[%d]&nbsp;&nbsp;%s" % (i + 1, r), st["ref"]))

    # ---------------------------------------------------------------- after the paper (outside the page count)
    S.append(PageBreak())
    S.append(Paragraph(small_caps("Division of Work"), st["h1"]))
    p(TEAM["division_done"].replace(" so far", ""), first=True)
    S.append(Paragraph(small_caps("AI-Use Statement"), st["h1"]))
    p("AI tools were used extensively in this project. An AI coding assistant (Claude Code, Anthropic) was used, "
      "under our direction, to inspect the recordings, write the Python analysis and figure scripts, run them on "
      "the raw data, and draft the run notes, this report, the status reports and the slides. The project "
      "question, the metric and the separation criterion were fixed in our proposal before the analysis. We decided "
      "on the drone model, the control and the checks, in part following the assistant’s suggestions, and we "
      "reviewed the code and the results. We are "
      "responsible for every line of code and every claim in this report.", first=True)
    S.append(Paragraph(small_caps("Code and Data"), st["h1"]))
    p("All processing code is our own Python 3 code built on NumPy [8], SciPy [9], Matplotlib [10] and h5py [11]; "
      "SciPy and h5py are used only to read the MATLAB files, and the STFT and the metric are implemented "
      "directly with NumPy. No published processing code was reused. The code ZIP contains a README that lists "
      "which script produces which figure and table. The raw data (about 7,500 recordings per target) is too "
      "large to include and is available from Figshare [3].", first=True)

    # ---------------------------------------------------------------- layout
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    x1, x2 = SIDE, SIDE + COL + GUTTER
    body_h = PAGE_H - TOP - BOTTOM
    pad = dict(leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    first = PageTemplate(id="first", frames=[
        Frame(SIDE, PAGE_H - TOP - TITLE_H, PAGE_W - 2 * SIDE, TITLE_H, **pad),
        Frame(x1, BOTTOM, COL, body_h - TITLE_H - 6, **pad),
        Frame(x2, BOTTOM, COL, body_h - TITLE_H - 6, **pad)])
    later = PageTemplate(id="later", frames=[Frame(x1, BOTTOM, COL, body_h, **pad),
                                             Frame(x2, BOTTOM, COL, body_h, **pad)])
    doc = BaseDocTemplate(OUT, pagesize=letter, pageTemplates=[first, later],
                          title="Micro-Doppler Separation Across Distance",
                          author=", ".join(TEAM["students"]), subject="Radar Principles Part B, Project 016")
    doc.build(S)
    print("wrote %s, %d pages" % (os.path.relpath(OUT, ROOT), doc.page))


if __name__ == "__main__":
    build()
