#!/usr/bin/env python3
"""Figures for the final report (single IEEE column, serif) and for the slides (16:9, sans).

Run from the project folder after cw_distance.py, cw_model_check.py and web/build_page.py:

    .venv/bin/python report/make_figures.py

Reads  outputs/distance_per_recording.csv, outputs/model_check.json, web/page_data.json
Writes report/figures/fig1..fig5 (.png) and report/figures/slide_*.png
"""
import csv
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "figures")

C = {"drone": "#C8501E", "ref": "#22303F", "ctrl": "#2B7BB9"}
NAME = {"drone": "Inspire 2", "ref": "Corner reflector", "ctrl": "Mavic 2 Pro (control)"}
MARK = {"drone": "o", "ref": "s", "ctrl": "^"}
TARGET = {"Inspire 2": "drone", "Corner Reflector": "ref", "Mavic 2 Pro": "ctrl"}
NEAR_HZ, ANALYSIS_HZ = 64.0, 1000.0


def style(kind):
    plt.rcdefaults()
    if kind == "paper":
        plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Times"],
                             "mathtext.fontset": "stix", "font.size": 8, "axes.labelsize": 8,
                             "axes.titlesize": 8, "legend.fontsize": 7, "xtick.labelsize": 7,
                             "ytick.labelsize": 7, "axes.linewidth": 0.6, "lines.linewidth": 0.8,
                             "savefig.dpi": 600})
    else:
        plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica Neue", "Arial"],
                             "font.size": 15, "axes.labelsize": 15, "axes.titlesize": 15,
                             "legend.fontsize": 13, "xtick.labelsize": 13, "ytick.labelsize": 13,
                             "axes.linewidth": 0.9, "lines.linewidth": 1.4, "savefig.dpi": 200,
                             "axes.spines.top": False, "axes.spines.right": False})
    plt.rcParams.update({"axes.grid": True, "grid.color": "#D9DCE0", "grid.linewidth": 0.4,
                         "legend.frameon": False, "savefig.facecolor": "white"})


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path)
    plt.close(fig)
    print("wrote", os.path.relpath(path, ROOT))


def load():
    page = json.load(open(os.path.join(ROOT, "web", "page_data.json")))
    model = json.load(open(os.path.join(ROOT, "outputs", "model_check.json")))
    vals = {}
    for r in csv.DictReader(open(os.path.join(ROOT, "outputs", "distance_per_recording.csv"))):
        vals.setdefault((int(r["distance_m"]), TARGET[r["target"]]), []).append(float(r["off_zero_fraction"]))
    return page, model, {k: np.array(v) for k, v in vals.items()}


def spectrogram_pair(page, size, name, cbar_label="dB re carrier"):
    pair = page["pair"]
    f, t = np.array(pair["f"]), np.array(pair["t"]) * 1e3
    fig, axes = plt.subplots(1, 2, figsize=size, sharey=True, constrained_layout=True)
    for ax, key, title in ((axes[0], "drone", "Inspire 2, 4 m"), (axes[1], "ref", "Corner reflector, 4 m")):
        im = ax.pcolormesh(t, f, np.array(pair[key]["db"]), vmin=-100, vmax=0, cmap="magma",
                           shading="nearest", rasterized=True)
        ax.set_title(title)
        ax.set_xlabel("Time (ms)")
        ax.grid(False)
    axes[0].set_ylabel("Doppler (Hz)")
    fig.colorbar(im, ax=axes, label=cbar_label, pad=0.02, aspect=30)
    save(fig, name)


def mean_spectra(page, size, name, distances=(4, 10, 16), keys=("ref", "ctrl", "drone"), horizontal=False):
    mean = page["mean"]
    f = np.array(mean["f"])
    sel = np.abs(f) <= 1250
    if horizontal:
        fig, axes = plt.subplots(1, len(distances), figsize=size, sharey=True, constrained_layout=True)
    else:
        fig, axes = plt.subplots(len(distances), 1, figsize=size, sharex=True, constrained_layout=True)
    for ax, d in zip(np.atleast_1d(axes), distances):
        ax.axvspan(-NEAR_HZ, NEAR_HZ, color="#9AA3AD", alpha=0.35, lw=0)
        for edge in (-ANALYSIS_HZ, ANALYSIS_HZ):
            ax.axvline(edge, color="#555555", ls="--", lw=0.6)
        for key in keys:
            ax.plot(f[sel], np.array(mean["%d_%s" % (d, key)])[sel], color=C[key], label=NAME[key],
                    lw=plt.rcParams["lines.linewidth"] * (1.25 if key == "drone" else 1.0))
        ax.set_ylim(-95, 5)
        ax.set_xlim(-1250, 1250)
        ax.text(0.02, 0.9, "%d m" % d, transform=ax.transAxes, va="top", fontweight="bold")
        if horizontal:
            ax.set_xlabel("Doppler (Hz)")
    if horizontal:
        axes[0].set_ylabel("Mean power (dBc)")
        axes[-1].legend(loc="upper right")
    else:
        axes[-1].set_xlabel("Doppler (Hz)")
        axes[1].set_ylabel("Mean power (dB re carrier)")
        axes[0].legend(loc="upper right", handlelength=1.4, borderaxespad=0.2)
    save(fig, name)


def box_plot(vals, size, name, keys=("drone", "ref", "ctrl"), points=True):
    rng = np.random.default_rng(1)
    fig, ax = plt.subplots(figsize=size, constrained_layout=True)
    width = 0.8 / len(keys)
    for i, d in enumerate((4, 10, 16)):
        for j, key in enumerate(keys):
            v = vals[(d, key)]
            x = i + (j - (len(keys) - 1) / 2.0) * width
            p5, q1, med, q3, p95 = np.percentile(v, [5, 25, 50, 75, 95])
            if points:
                ax.scatter(x + rng.uniform(-0.3, 0.3, v.size) * width, v, s=1.2, color=C[key], alpha=0.18,
                           linewidths=0, rasterized=True)
            ax.add_patch(plt.Rectangle((x - 0.36 * width, q1), 0.72 * width, q3 - q1, facecolor=C[key],
                                       alpha=0.75, edgecolor=C[key], lw=0.6, zorder=3))
            ax.plot([x - 0.36 * width, x + 0.36 * width], [med, med], color="white", lw=1.0, zorder=4)
            for lo, hi in ((p5, q1), (q3, p95)):
                ax.plot([x, x], [lo, hi], color=C[key], lw=0.7, zorder=3)
            ax.scatter([x], [med], marker=MARK[key], s=9 if size[0] < 5 else 40, color=C[key],
                       edgecolors="white", linewidths=0.4, zorder=5, label=NAME[key] if i == 0 else None)
    ax.set_yscale("log")
    ax.set_xticks(range(3))
    ax.set_xticklabels(["4 m", "10 m", "16 m"])
    ax.set_xlim(-0.6, 2.6)
    ax.set_xlabel("Labelled distance")
    ax.set_ylabel("Off-zero energy fraction")
    ax.grid(True, which="both", axis="y")
    ax.grid(False, axis="x")
    ax.legend(loc="upper right")
    save(fig, name)


def fine_spectrum(page, model, size, name):
    fine = page["fine"]
    f = fine["f0"] + fine["df"] * np.arange(len(fine["drone"]))
    sel = np.abs(f) <= 2200
    fmax = model["model"]["f_max_hz"]
    fbp = model["blade_passage_hz"]["median"]
    fig, ax = plt.subplots(figsize=size, constrained_layout=True)
    for k in range(1, 11):
        for s in (-1, 1):
            ax.axvline(s * k * fbp, color="#9AA3AD", lw=0.4, ls=":", zorder=1)
    ax.plot(f[sel], np.array(fine["drone"])[sel], color=C["drone"], lw=0.5, label="Inspire 2, 2 m")
    ax.plot(f[sel], np.array(fine["ref"])[sel], color=C["ref"], lw=0.6, label="Corner reflector, 2 m")
    for s in (-1, 1):
        ax.axvline(s * fmax, color="black", ls="--", lw=0.8,
                   label=r"model $f_{\max}=\pm%.0f$ Hz" % fmax if s == 1 else None)
    ax.set_xlim(-2200, 2200)
    ax.set_ylim(-95, -30)
    ax.set_xlabel("Doppler (Hz)")
    ax.set_ylabel("Mean power (dBc)")
    ax.grid(False, axis="x")
    ax.legend(loc="upper right", borderaxespad=0.2)
    save(fig, name)


def distance_trends(page, model, size, name, panels=("metric", "rotor")):
    fig, axes = plt.subplots(len(panels), 1, figsize=size, constrained_layout=True)
    axes = np.atleast_1d(axes)
    for ax, panel in zip(axes, panels):
        if panel == "metric":
            alld = page["alld"]
            for key in ("drone", "ctrl", "ref"):
                ax.plot(alld["d"], alld[key], color=C[key], marker=MARK[key], ms=plt.rcParams["font.size"] / 3.0,
                        label=NAME[key])
            for d in (4, 10, 16):
                ax.axvline(d, color="#9AA3AD", lw=0.5, ls=":")
            ax.set_yscale("log")
            ax.set_xticks(range(2, 31, 4))
            ax.set_ylabel("Median off-zero fraction")
            ax.set_xlabel("Labelled distance (m)")
            ax.legend(loc="upper right")
        else:
            ds = model["distance_scaling"]
            d = np.array(ds["distances_m"], float)
            y = np.array([np.nan if v is None else v for v in ds["excess_dbc"]["rotor"]], float)
            ax.plot(d, y, color=C["drone"], marker="o", ms=plt.rcParams["font.size"] / 3.0,
                    label="Rotor lines, 100–1000 Hz (fit $%.0f$ dB/decade)" % ds["slopes_db_per_decade"]["rotor"])
            ref = y[0] - 40 * np.log10(d / d[0])
            ax.plot(d, ref, color="black", ls="--", lw=0.8, label=r"$R^{-4}$ ($-40$ dB/decade)")
            ax.set_xscale("log")
            ax.set_xticks([2, 4, 6, 8, 10, 14])
            ax.set_xticklabels(["2", "4", "6", "8", "10", "14"])
            ax.minorticks_off()
            ax.set_ylabel("Power above floor (dBc)")
            ax.set_xlabel("Labelled distance (m)")
            ax.legend(loc="upper right")
    save(fig, name)


def main():
    os.makedirs(OUT, exist_ok=True)
    page, model, vals = load()

    style("paper")
    spectrogram_pair(page, (3.5, 2.05), "fig1_spectrogram_pair.png")
    mean_spectra(page, (3.5, 3.7), "fig2_mean_spectra.png")
    box_plot(vals, (3.5, 2.5), "fig3_distance_boxplot.png")
    fine_spectrum(page, model, (3.5, 2.2), "fig5_fine_spectrum.png")
    distance_trends(page, model, (3.5, 3.6), "fig4_distance_trends.png")

    style("slides")
    spectrogram_pair(page, (12, 5.2), "slide_spectrogram_pair.png")
    box_plot(vals, (9.5, 5.6), "slide_boxplot.png", keys=("drone", "ref"))
    box_plot(vals, (9.5, 5.6), "slide_boxplot_control.png")
    fine_spectrum(page, model, (9.5, 5.2), "slide_fine_spectrum.png")
    distance_trends(page, model, (9.5, 5.2), "slide_all_distances.png", panels=("metric",))

    # numbers quoted in the report text
    alld = page["alld"]
    d = np.array(alld["d"])
    ratio = 10 * np.log10(np.array(alld["drone"]) / np.array(alld["ref"]))
    ratio_c = 10 * np.log10(np.array(alld["ctrl"]) / np.array(alld["ref"]))
    far = d >= 20
    print("Inspire/reflector median ratio, 20-30 m (first 100 recordings): median %.1f dB, range %.1f to %.1f dB"
          % (np.median(ratio[far]), ratio[far].min(), ratio[far].max()))
    print("Mavic/reflector median ratio, 20-30 m: median %.1f dB, range %.1f to %.1f dB"
          % (np.median(ratio_c[far]), ratio_c[far].min(), ratio_c[far].max()))
    print("Inspire/reflector by distance (dB):", dict(zip(d.tolist(), np.round(ratio, 1).tolist())))


if __name__ == "__main__":
    main()
