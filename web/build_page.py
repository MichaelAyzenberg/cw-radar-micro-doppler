#!/usr/bin/env python3
"""Build the project explainer page: measure the data it shows and inject it into the template.

Usage (from the project folder, after cw_distance.py and cw_model_check.py have run):

    .venv/bin/python web/build_page.py

Writes web/page_data.json and web/micro_doppler_explainer.html.
"""
import csv
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from cw_pilot import FS_HZ, center, load_iq, off_zero_fraction, stft_power  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TARGETS = ["Inspire 2", "Corner Reflector", "Mavic 2 Pro"]
KEYS = {"Inspire 2": "drone", "Corner Reflector": "ref", "Mavic 2 Pro": "ctrl"}
N = 16384


def r1(a):
    return [round(float(v), 1) for v in a]


def paths(d, t, limit=None):
    return sorted(glob.glob("%dm/%s/Raw File/*.mat" % (d, t)))[:limit]


def main():
    data = {}

    # A. pilot spectrogram pair (4 m, recording 001), dB re carrier
    pair = {}
    for key, p in (("drone", "4m/Inspire 2/Raw File/Inspire 2_4m_001.mat"),
                   ("ref", "4m/Corner Reflector/Raw File/Corner Reflector_4m_001.mat")):
        x, _ = load_iq(p)
        f, t, pw = stft_power(center(x))
        carrier = np.median(pw[np.argmin(np.abs(f))])
        sel = np.abs(f) <= 1000
        db = 10 * np.log10(pw[sel] / carrier)
        pair[key] = {"file": os.path.basename(p), "db": [r1(row) for row in db]}
        pair["f"] = r1(f[sel])
        pair["t"] = [round(float(v), 4) for v in t]
    data["pair"] = pair

    # B. mean STFT spectra (32 Hz bins) for three targets at 4, 10, 16 m, all recordings
    mean = {"f": None}
    for d in (4, 10, 16):
        for tname in TARGETS:
            acc, n = 0.0, 0
            for p in paths(d, tname):
                x, _ = load_iq(p)
                f, _, pw = stft_power(center(x))
                acc = acc + pw.mean(axis=1) / np.median(pw[np.argmin(np.abs(f))])
                n += 1
            sel = np.abs(f) <= 1504
            mean["f"] = r1(f[sel])
            mean["%d_%s" % (d, KEYS[tname])] = [round(float(v), 2) for v in 10 * np.log10(acc[sel] / n)]
            print("mean spectrum", d, tname, n)
    data["mean"] = mean

    # C. per-recording metric: box statistics and a sample of points
    rows = list(csv.DictReader(open("outputs/distance_per_recording.csv")))
    rng = np.random.default_rng(1)
    box = {}
    for d in (4, 10, 16):
        for tname in TARGETS:
            v = np.array([float(r["off_zero_fraction"]) for r in rows
                          if int(r["distance_m"]) == d and r["target"] == tname])
            q = np.percentile(v, [5, 25, 50, 75, 95])
            box["%d_%s" % (d, KEYS[tname])] = {"n": int(v.size), "q": [float("%.4g" % x) for x in q],
                                               "pts": [float("%.3g" % x) for x in rng.choice(v, 90, replace=False)]}
    data["box"] = box

    # D. full-frame mean spectra at 2 m (4 Hz bins), Inspire 2 and reflector
    win = np.hanning(N + 1)[:-1]
    F = np.fft.fftshift(np.fft.fftfreq(N, 1.0 / FS_HZ))
    fine = {}
    for tname in ("Inspire 2", "Corner Reflector"):
        acc, n = 0.0, 0
        for p in paths(2, tname):
            x, _ = load_iq(p)
            pw = np.abs(np.fft.fftshift(np.fft.fft(center(x) * win))) ** 2
            acc = acc + pw / pw.max()
            n += 1
        sel = np.abs(F) <= 2500
        fine[KEYS[tname]] = r1(10 * np.log10(acc[sel] / n))
        fine["f0"], fine["df"] = float(F[sel][0]), 4.0
        print("fine spectrum", tname, n)
    data["fine"] = fine

    # E. model check numbers
    data["model"] = json.load(open("outputs/model_check.json"))
    data["model"]["measured_extent_hz_2m"].pop("definition", None)

    # F. median metric at every distance (first 100 recordings per cell)
    alld = {"d": list(range(2, 31, 2))}
    for tname in TARGETS:
        med = []
        for d in alld["d"]:
            v = []
            for p in paths(d, tname, 100):
                x, _ = load_iq(p)
                f, _, pw = stft_power(center(x))
                v.append(off_zero_fraction(f, pw, 64, 1000))
            med.append(float("%.4g" % np.median(v)))
        alld[KEYS[tname]] = med
        print("all distances", tname)
    data["alld"] = alld

    # G. raw (unshifted) spectrum of one reflector recording, 16 Hz steps (max of 4 bins)
    x, _ = load_iq("4m/Corner Reflector/Raw File/Corner Reflector_4m_001.mat")
    pw = np.abs(np.fft.fftshift(np.fft.fft(x * win))) ** 2
    pw = pw / pw.max()
    sel = np.where((F >= -4096) & (F < 4096))[0]
    blocks = pw[sel].reshape(-1, 4).max(axis=1)
    data["raw"] = {"f0": float(F[sel][0]) + 6.0, "df": 16.0, "db": r1(10 * np.log10(blocks))}

    with open(os.path.join(HERE, "page_data.json"), "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
    inject()


def inject():
    blob = open(os.path.join(HERE, "page_data.json")).read()
    html = open(os.path.join(HERE, "template.html")).read()
    assert "/*__DATA__*/null" in html
    out = os.path.join(HERE, "micro_doppler_explainer.html")
    with open(out, "w") as fh:
        fh.write(html.replace("/*__DATA__*/null", blob))
    print("wrote %s (%.0f kB)" % (out, os.path.getsize(out) / 1e3))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--inject-only":
        inject()
    else:
        main()
