#!/usr/bin/env python3
"""Checks on the distance comparison: band sensitivity, a second-drone control,
and mean Doppler spectra. Writes outputs/diagnostics.md and
outputs/diag_mean_spectra.png.

Usage (from the project folder):

    .venv/bin/python cw_diagnostics.py
"""
import glob

import numpy as np

from cw_pilot import center, load_iq, off_zero_fraction, stft_power

DISTANCES = (4, 10, 16)
TARGETS = ("Inspire 2", "Corner Reflector", "Mavic 2 Pro")   # drone, reference, control drone
REF = "Corner Reflector"
NEAR_HZ = 64.0
BANDS_HZ = (1000.0, 768.0, 512.0)


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    q, mean_spec = {}, {}
    for d in DISTANCES:
        for t in TARGETS:
            vals = {b: [] for b in BANDS_HZ}
            acc, n = 0.0, 0
            for p in sorted(glob.glob("%dm/%s/Raw File/*.mat" % (d, t))):
                x, _ = load_iq(p)
                f, _, pw = stft_power(center(x))
                for b in BANDS_HZ:
                    vals[b].append(off_zero_fraction(f, pw, NEAR_HZ, b))
                acc = acc + pw.mean(axis=1) / np.median(pw[np.argmin(np.abs(f))])
                n += 1
            q[(d, t)] = {b: np.percentile(vals[b], [25, 50, 75]) for b in BANDS_HZ}
            mean_spec[(d, t)] = (f, acc / n, n)
            print("%2d m %-16s %d recordings" % (d, t, n))

    lines = ["# Diagnostics for the distance comparison", "",
             "Off-zero fraction x1e-6 as Q25 / median / Q75, near-zero band +/-%g Hz, all recordings." % NEAR_HZ,
             "\"Met\" is drone Q25 > reflector Q75. Mavic 2 Pro is a control from the drone sessions."]
    for b in BANDS_HZ:
        lines += ["", "## Analysis band +/-%g Hz" % b, "",
                  "| Distance | Target | Q25 | Median | Q75 | Median ratio to reflector (dB) | Met vs reflector |",
                  "|---|---|---|---|---|---|---|"]
        for d in DISTANCES:
            r = q[(d, REF)][b]
            for t in TARGETS:
                v = q[(d, t)][b]
                extra = ("| | |" if t == REF else
                         "| %.1f | %s |" % (10 * np.log10(v[1] / r[1]), "yes" if v[0] > r[2] else "no"))
                lines.append("| %d m | %s | %.2f | %.2f | %.2f %s" % (d, t, 1e6 * v[0], 1e6 * v[1], 1e6 * v[2], extra))
    with open("outputs/diagnostics.md", "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))

    fig, axs = plt.subplots(1, len(DISTANCES), figsize=(16, 4.5), sharey=True)
    for ax, d in zip(axs, DISTANCES):
        for t, c in zip(TARGETS, ("#c0392b", "#2c3e50", "#2980b9")):
            f, a, n = mean_spec[(d, t)]
            m = np.abs(f) <= 1500
            ax.plot(f[m], 10 * np.log10(a[m]), color=c, lw=1.2, label=t)
        ax.axvspan(-1000, 1000, color="0.93", zorder=0)
        ax.set_title("%d m, mean of %d recordings per target" % (d, n))
        ax.set_xlabel("Doppler (Hz)")
        ax.set_ylim(-90, -40)
        ax.grid(alpha=0.3)
    axs[0].set_ylabel("Time-averaged power (dBc)")
    axs[0].legend()
    fig.savefig("outputs/diag_mean_spectra.png", dpi=130, bbox_inches="tight")


if __name__ == "__main__":
    main()
