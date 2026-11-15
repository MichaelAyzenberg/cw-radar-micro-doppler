#!/usr/bin/env python3
"""Blade-tip Doppler model check for the Inspire 2 lines in the TSMS CW data.

Usage (from the project folder):

    .venv/bin/python cw_model_check.py

Uses the full 0.25 s frame (4 Hz bins) to measure the line frequencies, compares
them with a rotating-blade model, and checks how the line power falls with
distance. Writes outputs/model_check.png and outputs/model_check.json.

Model (Chen et al. 2006, rotating blade seen in the rotor plane):
  blade-passage rate   f_bp  = n_blades * f_rot
  tip speed            v_tip = 2 pi L f_rot
  max Doppler          f_max = 2 v_tip / lambda = (4 pi L / lambda) f_rot
  two-way echo power   ~ R^-4  (40 dB per decade of distance)
"""
import glob
import json

import numpy as np

from cw_pilot import FS_HZ, center, load_iq

C = 299792458.0
CARRIER_HZ = 2.495e9            # CW centre frequency, Han and Jung 2026
LAMBDA_M = C / CARRIER_HZ
DRONE = "Inspire 2"
BLADE_RADIUS_M = 0.5 * 15 * 0.0254   # 1550T propeller, 15 inch diameter
N_BLADES = 2
MASS_KG = (3.44, 4.25)          # DJI spec: weight with two batteries and no camera, and max take-off weight
N_ROTORS = 4
CT_RANGE = (0.09, 0.12)         # assumed static thrust coefficient range for a 15x5 propeller
RHO = 1.2

N = 16384
BIN_HZ = FS_HZ / N
F = np.fft.fftshift(np.fft.fftfreq(N, 1.0 / FS_HZ))
WIN = np.hanning(N + 1)[:-1]
COMB_HZ = 1000.0 / 14.0         # Inspire 2: narrow, stable lines at multiples of 71.4 Hz (not rotor lines)
IMAGE_HZ = -2048.0              # I/Q image of the reference tone after centering
# The blade-passage rate is read from its 2nd harmonic: the search range holds no comb line
# (comb lines sit at 214 and 286 Hz), while the fundamental range would include the comb line at 143 Hz.
BP2_SEARCH_HZ = (232.0, 280.0)


def spectrum(path):
    """Full-frame power spectrum in dB-linear units relative to the carrier peak."""
    x, _ = load_iq(path)
    p = np.abs(np.fft.fftshift(np.fft.fft(center(x) * WIN))) ** 2
    return p / p.max()


def spectra(distance_m, target, limit=None):
    paths = sorted(glob.glob("%dm/%s/Raw File/*.mat" % (distance_m, target)))[:limit]
    return np.array([spectrum(p) for p in paths])


def comb_mask(tol_bins=1):
    """True for bins within tol_bins of a non-zero multiple of the comb spacing."""
    k = np.round(F / COMB_HZ)
    return (np.abs(F - k * COMB_HZ) <= tol_bins * BIN_HZ) & (k != 0)


def band(lo, hi):
    return (np.abs(F) >= lo) & (np.abs(F) < hi)


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker

    comb = comb_mask()
    out = {"carrier_hz": CARRIER_HZ, "lambda_m": LAMBDA_M, "blade_radius_m": BLADE_RADIUS_M,
           "n_blades": N_BLADES, "bin_hz": BIN_HZ}

    # ---- 1. blade-passage fundamental per recording (2 m and 4 m, all recordings)
    s2, s4 = spectra(2, DRONE), spectra(4, DRONE)
    sel = np.where((F >= BP2_SEARCH_HZ[0]) & (F <= BP2_SEARCH_HZ[1]))[0]
    f_bp = {}
    for d, s in ((2, s2), (4, s4)):
        sym = s[:, sel] + s[:, (N - sel) % N]        # add the mirror (negative-Doppler) bins
        f_bp[d] = F[sel][np.argmax(sym, axis=1)] / 2.0
    all_bp = np.concatenate([f_bp[2], f_bp[4]])
    q = np.percentile(all_bp, [5, 25, 50, 75, 95])
    f_bp_med = float(q[2])
    f_rot = f_bp_med / N_BLADES
    v_tip = 2 * np.pi * BLADE_RADIUS_M * f_rot
    f_max = 2 * v_tip / LAMBDA_M
    out["blade_passage_hz"] = {"p5": q[0], "q25": q[1], "median": q[2], "q75": q[3], "p95": q[4],
                               "n_recordings": int(all_bp.size)}
    out["model"] = {"f_rot_hz": f_rot, "rpm": 60 * f_rot, "tip_speed_m_s": v_tip, "f_max_hz": f_max,
                    "modulation_index_4piL_over_lambda": 4 * np.pi * BLADE_RADIUS_M / LAMBDA_M}

    # independent rough estimate of hover rotor speed from thrust: T = CT rho n^2 D^4
    d_prop = 2 * BLADE_RADIUS_M
    n_hover = [float(np.sqrt(mass * 9.81 / N_ROTORS / (ct * RHO * d_prop ** 4)))
               for mass, ct in ((MASS_KG[0], CT_RANGE[1]), (MASS_KG[1], CT_RANGE[0]))]
    out["hover_estimate"] = {"mass_kg": MASS_KG, "ct_range": CT_RANGE, "f_rot_hz_range": n_hover,
                             "blade_passage_hz_range": [N_BLADES * v for v in n_hover]}

    # ---- 2. Doppler extent of the rotor energy at 2 m (median per 100 Hz band, robust to narrow lines)
    mean2 = s2.mean(axis=0)
    clean = ~comb & (np.abs(F - IMAGE_HZ) > 40)
    floor = np.median(mean2[band(2200, 2800) & clean])
    edges = np.arange(100, 2200, 100.0)
    excess = np.array([10 * np.log10(np.median(mean2[band(lo, lo + 100) & clean]) / floor) for lo in edges])
    below = np.where(excess < 6.0)[0]
    extent = float(edges[below[0]]) if below.size else float("nan")
    out["measured_extent_hz_2m"] = {"definition": "lower edge of the first 100 Hz band whose median power "
                                    "(comb and image bins removed) is <6 dB above the 2.2-2.8 kHz floor",
                                    "value": extent, "band_edges_hz": edges.tolist(),
                                    "excess_db": excess.tolist()}

    # ---- 3. power vs distance: rotor lines (non-comb, 100-1000 Hz), comb (1.5-3 kHz), 71 Hz line
    dists = np.array([2, 4, 6, 8, 10, 12, 14, 16])
    far = np.concatenate([spectra(d, DRONE, 100) for d in (26, 28, 30)]).mean(axis=0)
    sets = {"rotor": band(100, 1000) & ~comb,
            "comb": band(1500, 3000) & comb_mask(0) & (np.abs(F - IMAGE_HZ) > 40),
            "line71": band(COMB_HZ - 2 * BIN_HZ, COMB_HZ + 2 * BIN_HZ)}
    curves, means = {k: [] for k in sets}, {2: mean2, 4: s4.mean(axis=0)}
    for d in dists:
        m = means[d] if d in means else spectra(d, DRONE, 200).mean(axis=0)
        means[d] = m
        for k, b in sets.items():
            diff = m[b].mean() - far[b].mean()
            curves[k].append(10 * np.log10(diff) if diff > 0.25 * far[b].mean() else np.nan)
    curves = {k: np.array(v) for k, v in curves.items()}
    slopes = {}
    for k, v in curves.items():
        ok = np.isfinite(v) & (dists <= 10)
        slopes[k] = float(np.polyfit(np.log10(dists[ok]), v[ok], 1)[0])
        slopes[k + "_fit_distances_m"] = dists[ok].tolist()
    rotor_db, comb_db, line_db = curves["rotor"], curves["comb"], curves["line71"]
    out["distance_scaling"] = {"distances_m": dists.tolist(),
                               "excess_dbc": {k: [None if np.isnan(x) else float(x) for x in v]
                                              for k, v in curves.items()},
                               "slopes_db_per_decade": slopes, "radar_equation_slope": -40.0,
                               "floor": "mean of 26, 28, 30 m Inspire 2 spectra, same bins; points less "
                                        "than 1 dB above that floor are dropped"}

    # ---- 4. share of the 64..1000 Hz off-zero power that sits in comb bins
    off = band(64 + BIN_HZ, 1000)
    share = {}
    for d in (4, 10, 16):
        share[str(d)] = float(means[d][off & comb].sum() / means[d][off].sum())
    out["comb_share_of_off_zero_power"] = share
    out["comb_bin_share_of_off_zero_band"] = float((off & comb).sum() / off.sum())
    l71 = sets["line71"]
    out["line71_share_of_off_zero_power"] = {str(d): float(means[d][off & l71].sum() / means[d][off].sum())
                                             for d in (4, 10, 16)}

    with open("outputs/model_check.json", "w") as fh:
        json.dump(out, fh, indent=2, default=float)
    print(json.dumps(out, indent=2, default=float))

    # ---- figure
    fig, axs = plt.subplots(2, 2, figsize=(14, 9))
    ax = axs[0, 0]
    m = np.abs(F) <= 2500
    refl = spectra(2, "Corner Reflector", 200).mean(axis=0)
    ax.plot(F[m], 10 * np.log10(refl[m]), color="#2c3e50", lw=0.7, label="Corner Reflector, 2 m")
    ax.plot(F[m], 10 * np.log10(mean2[m]), color="#c0392b", lw=0.7, label="Inspire 2, 2 m")
    for k in range(1, 11):
        for sgn in (-1, 1):
            ax.axvline(sgn * k * f_bp_med, color="0.6", lw=0.5, ls=":", zorder=0)
    for sgn in (-1, 1):
        ax.axvline(sgn * f_max, color="k", lw=1.2, ls="--", label="model f_max = ±%.0f Hz" % f_max if sgn > 0 else None)
    ax.set_title("Mean full-frame spectrum (%d recordings, 4 Hz bins)\ndotted: multiples of the %.0f Hz blade-passage rate"
                 % (len(s2), f_bp_med), fontsize=10)
    ax.set_xlabel("Doppler (Hz)"); ax.set_ylabel("Power (dBc)"); ax.set_ylim(-95, -35)
    ax.legend(fontsize=8, loc="upper right"); ax.grid(alpha=0.3)

    ax = axs[0, 1]
    bins = np.arange(BP2_SEARCH_HZ[0] / 2 - 1, BP2_SEARCH_HZ[1] / 2 + 2, 2.0)
    ax.hist([f_bp[2], f_bp[4]], bins=bins, stacked=True, color=["#c0392b", "#e59866"], label=["2 m", "4 m"])
    lo, hi = out["hover_estimate"]["blade_passage_hz_range"]
    ax.axvspan(lo, hi, color="0.85", zorder=0, label="rough thrust estimate %.0f–%.0f Hz" % (lo, hi))
    ax.set_title("Blade-passage rate per recording (half the strongest line in %.0f–%.0f Hz)\nmedian %.0f Hz → %.0f rev/s "
                 "(%.0f rpm), tip speed %.0f m/s" % (BP2_SEARCH_HZ[0], BP2_SEARCH_HZ[1], f_bp_med, f_rot,
                                                     60 * f_rot, v_tip), fontsize=10)
    ax.set_xlabel("Frequency (Hz)"); ax.set_ylabel("Recordings"); ax.legend(fontsize=8)

    ax = axs[1, 0]
    ax.bar(edges + 50, excess, width=90, color="#c0392b", alpha=0.8)
    ax.axhline(6, color="0.4", lw=0.8, ls=":")
    ax.axvline(f_max, color="k", lw=1.2, ls="--", label="model f_max = %.0f Hz" % f_max)
    ax.set_title("Inspire 2 at 2 m: median power above floor per 100 Hz of |Doppler|\n"
                 "(71 Hz comb and image bins removed; floor = 2.2–2.8 kHz)", fontsize=10)
    ax.set_xlabel("|Doppler| (Hz)"); ax.set_ylabel("Excess over floor (dB)"); ax.legend(fontsize=8); ax.grid(alpha=0.3)

    ax = axs[1, 1]
    ax.semilogx(dists, rotor_db, "o-", color="#c0392b", label="rotor lines, 100–1000 Hz (%.0f dB/decade)" % slopes["rotor"])
    ax.semilogx(dists, line_db, "^-", color="#e67e22", label="71 Hz line (%.0f dB/decade)" % slopes["line71"])
    ax.semilogx(dists, comb_db, "s-", color="#8e44ad", label="71 Hz comb, 1.5–3 kHz (%.0f dB/decade)" % slopes["comb"])
    ref = rotor_db[0] - 40 * np.log10(dists / dists[0])
    ax.semilogx(dists, ref, "k--", lw=1, label="R⁻⁴ (−40 dB/decade)")
    ax.set_xticks(dists); ax.set_xticklabels([str(d) for d in dists])
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_title("Mean power above the 26–30 m floor vs distance (slopes fitted over 2–10 m)", fontsize=10)
    ax.set_xlabel("Labelled distance (m)"); ax.set_ylabel("Mean bin power (dBc)")
    ax.legend(fontsize=8); ax.grid(alpha=0.3, which="both")
    fig.tight_layout()
    fig.savefig("outputs/model_check.png", dpi=140, bbox_inches="tight")
    print("wrote outputs/model_check.png and outputs/model_check.json")


if __name__ == "__main__":
    main()
