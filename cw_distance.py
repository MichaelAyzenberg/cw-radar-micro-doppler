#!/usr/bin/env python3
"""TSMS CW radar: off-zero Doppler energy fraction vs distance, drone vs reflector.

Usage (from the project folder):

    .venv/bin/python cw_distance.py

Reads every recording of the drone model and the corner reflector at each
distance, computes the off-zero Doppler energy fraction with fixed settings,
and writes a per-recording CSV, a summary CSV/Markdown table and a figure to
outputs/.

Fixed analysis settings (chosen from the 4 m pilot, before this comparison):
  STFT           two-sided, periodic Hann, 2048 samples, 75% overlap (32 Hz bins)
  centering      reference tone at +1024 Hz shifted to 0 Hz
  analysis band  |Doppler| <= 1000 Hz
  near-zero band |Doppler| <= 64 Hz  (Hann main lobe of the carrier, +/-2 bins)
  metric         sum of linear STFT power with 64 Hz < |f| <= 1000 Hz
                 divided by sum of linear STFT power with |f| <= 1000 Hz
  criterion      drone 25th percentile > reflector 75th percentile

A control drone (default Mavic 2 Pro, recorded in the same sessions as the
drone and showing no blade lines at 10 m and beyond) is processed the same way.
It shows how much of a drone-vs-reflector margin comes from the difference
between the drone and reflector recording sessions. Pass --control "" to omit it.
"""
import argparse
import csv
import glob
import os

import numpy as np

from cw_pilot import EXPECTED_SAMPLES, TONE_HZ, center, find_tone, load_iq, off_zero_fraction, stft_power

NPERSEG = 2048
OVERLAP = 0.75
NEAR_HZ = 64.0
ANALYSIS_HZ = 1000.0


def recording_paths(root, distance_m, target):
    pattern = os.path.join(root, "%dm" % distance_m, target, "Raw File", "*.mat")
    return sorted(glob.glob(pattern))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".", help="folder holding the 4m, 10m, ... dataset folders")
    ap.add_argument("--drone", default="Inspire 2")
    ap.add_argument("--reference", default="Corner Reflector")
    ap.add_argument("--control", default="Mavic 2 Pro", help="same-session control drone ('' to omit)")
    ap.add_argument("--distances", type=int, nargs="+", default=[4, 10, 16])
    ap.add_argument("--output-prefix", default="outputs/distance")
    args = ap.parse_args()

    out_dir = os.path.dirname(args.output_prefix)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    groups = [("drone", args.drone), ("reference", args.reference)]
    if args.control:
        groups.append(("control", args.control))
    roles = [g[0] for g in groups]
    names = dict(groups)
    rows, skipped = [], []
    for d in args.distances:
        for role, target in groups:
            paths = recording_paths(args.root, d, target)
            if not paths:
                raise SystemExit("no recordings found for %s at %d m" % (target, d))
            for p in paths:
                x, info = load_iq(p)
                tone = find_tone(x)
                if info["n_samples"] != EXPECTED_SAMPLES or abs(tone - TONE_HZ) > 8:
                    skipped.append((p, info["n_samples"], tone))
                    continue
                f, _, pw = stft_power(center(x), NPERSEG, OVERLAP)
                rows.append({
                    "distance_m": d, "role": role, "target": target,
                    "file": os.path.relpath(p, args.root),
                    "rms": info["rms"],
                    "off_zero_fraction": off_zero_fraction(f, pw, NEAR_HZ, ANALYSIS_HZ),
                })
            print("%2d m  %-16s %d recordings" % (d, target, len(paths)))

    with open(args.output_prefix + "_per_recording.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    summary = []
    for d in args.distances:
        s = {"distance_m": d}
        for role in roles:
            v = np.array([r["off_zero_fraction"] for r in rows if r["distance_m"] == d and r["role"] == role])
            q25, med, q75 = np.percentile(v, [25, 50, 75])
            s.update({role + "_n": len(v), role + "_q25": q25, role + "_median": med,
                      role + "_q75": q75, role + "_min": v.min(), role + "_max": v.max()})
        s["median_ratio_db"] = 10 * np.log10(s["drone_median"] / s["reference_median"])
        s["criterion_met"] = bool(s["drone_q25"] > s["reference_q75"])
        if args.control:
            s["control_median_ratio_db"] = 10 * np.log10(s["control_median"] / s["reference_median"])
            s["control_vs_reference_met"] = bool(s["control_q25"] > s["reference_q75"])
            s["drone_vs_control_ratio_db"] = 10 * np.log10(s["drone_median"] / s["control_median"])
            s["drone_vs_control_met"] = bool(s["drone_q25"] > s["control_q75"])
        summary.append(s)

    with open(args.output_prefix + "_summary.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)

    met = [s["distance_m"] for s in summary if s["criterion_met"]]
    lines = [
        "# Off-zero Doppler energy fraction by distance",
        "",
        "Drone: %s. Reference: %s. Control drone: %s. Near-zero band +/-%g Hz, analysis band +/-%g Hz, "
        "Hann STFT %d samples, %d%% overlap." % (args.drone, args.reference, args.control or "none", NEAR_HZ, ANALYSIS_HZ,
                                                 NPERSEG, round(100 * OVERLAP)),
        "",
        "| Distance | Group | n | Q25 | Median | Q75 | IQR |",
        "|---|---|---|---|---|---|---|",
    ]
    for s in summary:
        for role, name in groups:
            lines.append("| %d m | %s | %d | %.3e | %.3e | %.3e | %.3e |" % (
                s["distance_m"], name, s[role + "_n"], s[role + "_q25"], s[role + "_median"],
                s[role + "_q75"], s[role + "_q75"] - s[role + "_q25"]))
    lines += ["", "| Distance | Drone Q25 > reflector Q75 | Median ratio (dB) |", "|---|---|---|"]
    for s in summary:
        lines.append("| %d m | %s | %.1f |" % (s["distance_m"], "yes" if s["criterion_met"] else "no",
                                              s["median_ratio_db"]))
    lines += ["", "Farthest tested distance meeting the proposal criterion (drone vs reflector): %s."
              % ("%d m" % max(met) if met else "none")]
    if args.control:
        yn = lambda b: "yes" if b else "no"
        lines += ["", "## Control: %s (same sessions as the drone)" % args.control, "",
                  "| Distance | Control Q25 > reflector Q75 | Control/reflector median (dB) | "
                  "Drone Q25 > control Q75 | Drone/control median (dB) |", "|---|---|---|---|---|"]
        for s in summary:
            lines.append("| %d m | %s | %.1f | %s | %.1f |" % (
                s["distance_m"], yn(s["control_vs_reference_met"]), s["control_median_ratio_db"],
                yn(s["drone_vs_control_met"]), s["drone_vs_control_ratio_db"]))
        lines += ["", "The control has its own blade signature at short range (visible lines at 4 m), so a "
                  "control pass there is a real drone signature. Where the control shows no lines "
                  "(10 m and beyond), its margin over the reflector estimates the session offset."]
    lines += [
              "", "Skipped recordings (wrong length or tone not at %g Hz): %d." % (TONE_HZ, len(skipped))]
    lines += ["- `%s` (%d samples, tone %+.0f Hz)" % s for s in skipped]
    with open(args.output_prefix + "_summary.md", "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = {"drone": "#c0392b", "reference": "#2c3e50", "control": "#2980b9"}
    offsets = dict(zip(roles, np.linspace(-0.27, 0.27, len(roles)))) if len(roles) > 2 else \
        {"drone": -0.2, "reference": 0.2}
    width = 0.22 if len(roles) > 2 else 0.3
    fig, ax = plt.subplots(figsize=(9, 5.4))
    rng = np.random.default_rng(0)
    for i, d in enumerate(args.distances):
        for role in roles:
            off = offsets[role]
            v = np.array([r["off_zero_fraction"] for r in rows if r["distance_m"] == d and r["role"] == role])
            ax.scatter(i + off + rng.uniform(-0.4 * width, 0.4 * width, v.size), v, s=4, alpha=0.25,
                       color=colors[role], linewidths=0)
            ax.boxplot(v, positions=[i + off], widths=width, whis=(5, 95), showfliers=False,
                       medianprops=dict(color="white", lw=1.6), patch_artist=True,
                       boxprops=dict(facecolor=colors[role], alpha=0.75, edgecolor=colors[role]),
                       whiskerprops=dict(color=colors[role]), capprops=dict(color=colors[role]))
    ax.set_yscale("log")
    ax.set_xticks(range(len(args.distances)))
    ax.set_xticklabels(["%d m" % s["distance_m"] for s in summary])
    ax.set_xlabel("Labelled distance")
    ax.set_ylabel("Off-zero Doppler energy fraction")
    ax.set_title("Off-zero energy fraction (%g Hz < |f| ≤ %g Hz over |f| ≤ %g Hz)\n"
                 "box = middle 50%%, whiskers = 5th–95th percentile, n = %d per group"
                 % (NEAR_HZ, ANALYSIS_HZ, ANALYSIS_HZ, summary[0]["drone_n"]), fontsize=10)
    ax.grid(axis="y", alpha=0.3, which="both")
    handles = [plt.Line2D([], [], marker="s", ls="", color=colors[r], label=names[r] + (" (control)" if r == "control" else "")) for r in roles]
    ax.legend(handles=handles, loc="upper right")
    fig.savefig(args.output_prefix + "_comparison.png", dpi=150, bbox_inches="tight")
    print("wrote %s_{per_recording.csv,summary.csv,summary.md,comparison.png}" % args.output_prefix)


if __name__ == "__main__":
    main()
