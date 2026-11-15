#!/usr/bin/env python3
"""TSMS CW radar pilot: side-by-side Doppler spectrograms of two recordings.

Usage (from the project folder):

    python3 cw_pilot.py "4m/Inspire 2/Raw File/Inspire 2_4m_001.mat" \
        "4m/Corner Reflector/Raw File/Corner Reflector_4m_001.mat" \
        --distance-m 4 --output outputs/pilot_4m.png

The first path is the drone, the second the reference (corner reflector).
A JSON file with the exact settings and measured numbers is written next to
the PNG.

Requires numpy, scipy, matplotlib and h5py (the corner-reflector files are
MAT v7.3 / HDF5, the drone files are MAT v5).
"""
import argparse
import json
import os

import numpy as np

FS_HZ = 65536.0          # sample rate stated in the TSMS paper
TONE_HZ = 1024.0         # baseband reference tone (verified at +1024 Hz in the raw FFT)
EXPECTED_SAMPLES = 16384


def load_iq(path):
    """Return (complex 1-D I/Q vector, info dict) from a TSMS CW .mat file."""
    with open(path, "rb") as fh:
        header = fh.read(10)
    if header == b"MATLAB 7.3":
        import h5py
        with h5py.File(path, "r") as f:
            d = f["data"][()]
        x = (d["real"] + 1j * d["imag"]).ravel()
        fmt = "MAT v7.3 (HDF5)"
        shape = list(d.shape)
    else:
        from scipy.io import loadmat
        d = loadmat(path)["data"]
        x = np.asarray(d).ravel()
        fmt = "MAT v5"
        shape = list(d.shape)
    if not np.iscomplexobj(x):
        raise ValueError("%s: variable 'data' is not complex" % path)
    info = {
        "path": path,
        "format": fmt,
        "variable": "data",
        "stored_shape": shape,
        "n_samples": int(x.size),
        "duration_s": x.size / FS_HZ,
        "rms": float(np.sqrt(np.mean(np.abs(x) ** 2))),
    }
    return x.astype(np.complex128), info


def find_tone(x, fs=FS_HZ):
    """Frequency (Hz) of the strongest bin in the unshifted full-length FFT."""
    spec = np.abs(np.fft.fft(x * np.hanning(x.size))) ** 2
    k = int(np.argmax(spec))
    return float(np.fft.fftfreq(x.size, 1.0 / fs)[k])


def center(x, tone_hz=TONE_HZ, fs=FS_HZ):
    """Shift the reference tone to 0 Hz so the frequency axis reads Doppler."""
    n = np.arange(x.size)
    return x * np.exp(-2j * np.pi * tone_hz * n / fs)


def stft_power(x, nperseg=2048, overlap=0.75, fs=FS_HZ):
    """Two-sided Hann STFT. Returns (doppler_hz, time_s, power[freq, time])."""
    hop = int(round(nperseg * (1.0 - overlap)))
    win = np.hanning(nperseg + 1)[:-1]            # periodic Hann
    n_frames = 1 + (x.size - nperseg) // hop
    idx = np.arange(nperseg)[None, :] + hop * np.arange(n_frames)[:, None]
    frames = x[idx] * win[None, :]
    spec = np.fft.fftshift(np.fft.fft(frames, axis=1), axes=1) / win.sum()
    f = np.fft.fftshift(np.fft.fftfreq(nperseg, 1.0 / fs))
    t = (hop * np.arange(n_frames) + nperseg / 2.0) / fs
    return f, t, (np.abs(spec) ** 2).T


def off_zero_fraction(f, power, near_hz, analysis_hz):
    """Linear STFT power outside |f|<=near_hz, over total, both within |f|<=analysis_hz."""
    inside = np.abs(f) <= analysis_hz
    off = inside & (np.abs(f) > near_hz)
    return float(power[off].sum() / power[inside].sum())


def label_from_path(path):
    return os.path.splitext(os.path.basename(path))[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("drone", help="drone .mat recording")
    ap.add_argument("reference", help="corner-reflector .mat recording")
    ap.add_argument("--distance-m", type=float, default=None, help="labelled distance (for titles)")
    ap.add_argument("--output", default="outputs/pilot.png")
    ap.add_argument("--nperseg", type=int, default=2048)
    ap.add_argument("--overlap", type=float, default=0.75)
    ap.add_argument("--span-hz", type=float, default=1000.0, help="displayed Doppler half-span")
    ap.add_argument("--dyn-range-db", type=float, default=100.0, help="colour scale depth below the carrier")
    ap.add_argument("--near-hz", type=float, default=64.0, help="pilot near-zero half-band (not final)")
    ap.add_argument("--analysis-hz", type=float, default=1000.0, help="pilot analysis half-bandwidth (not final)")
    args = ap.parse_args()

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    results = []
    for path in (args.drone, args.reference):
        x, info = load_iq(path)
        if info["n_samples"] != EXPECTED_SAMPLES:
            print("WARNING: %s has %d samples, expected %d" % (path, info["n_samples"], EXPECTED_SAMPLES))
        info["observed_tone_hz"] = find_tone(x)
        if abs(info["observed_tone_hz"] - TONE_HZ) > 8:
            print("WARNING: %s strongest tone at %.0f Hz, expected %.0f Hz"
                  % (path, info["observed_tone_hz"], TONE_HZ))
        f, t, p = stft_power(center(x), args.nperseg, args.overlap)
        # Reference each recording to its own zero-Doppler (carrier) bin, median over time,
        # so differences in receiver gain between sessions do not shift the colour scale.
        carrier = float(np.median(p[np.argmin(np.abs(f))]))
        info["carrier_power_db"] = 10 * np.log10(carrier)
        info["off_zero_fraction_pilot"] = off_zero_fraction(f, p, args.near_hz, args.analysis_hz)
        results.append((info, f, t, 10 * np.log10(p / carrier + 1e-30)))
        print("%s\n  %s, %d samples, tone at %+.0f Hz, rms %.4f, off-zero fraction %.3e"
              % (path, info["format"], info["n_samples"], info["observed_tone_hz"],
                 info["rms"], info["off_zero_fraction_pilot"]))

    dist = "" if args.distance_m is None else " at %g m" % args.distance_m
    vmin, vmax = -args.dyn_range_db, 0.0
    fig = plt.figure(figsize=(13, 8.5))
    gs = fig.add_gridspec(2, 3, width_ratios=[1, 1, 0.035], height_ratios=[1.5, 1], hspace=0.32, wspace=0.12)
    ax0 = fig.add_subplot(gs[0, 0])
    ax1 = fig.add_subplot(gs[0, 1], sharex=ax0, sharey=ax0)
    cax = fig.add_subplot(gs[0, 2])
    axs = fig.add_subplot(gs[1, :2])
    colors = ["#c0392b", "#2c3e50"]
    for ax, (info, f, t, pdb), role, col in zip((ax0, ax1), results, ("Drone", "Reference"), colors):
        sel = np.abs(f) <= args.span_hz
        df = f[1] - f[0]
        dt = t[1] - t[0]
        im = ax.imshow(pdb[sel], origin="lower", aspect="auto", cmap="viridis", vmin=vmin, vmax=vmax,
                       extent=[t[0] - dt / 2, t[-1] + dt / 2, f[sel][0] - df / 2, f[sel][-1] + df / 2])
        ax.set_title("%s%s\n%s.mat" % (role, dist, label_from_path(info["path"])), fontsize=10)
        ax.set_xlabel("Time (s)")
        axs.plot(f[sel], 10 * np.log10(np.mean(10 ** (pdb[sel] / 10), axis=1)), color=col, lw=1.3,
                 label="%s: %s" % (role, label_from_path(info["path"])))
    ax0.set_ylabel("Doppler (Hz)")
    plt.setp(ax1.get_yticklabels(), visible=False)
    fig.colorbar(im, cax=cax, label="Power (dB re each recording's carrier)")
    axs.axvspan(-args.near_hz, args.near_hz, color="0.85", zorder=0, label="pilot near-zero band (±%g Hz)" % args.near_hz)
    axs.set_xlim(-args.span_hz, args.span_hz)
    axs.set_ylim(vmin, 5)
    axs.set_xlabel("Doppler (Hz)")
    axs.set_ylabel("Time-averaged power (dBc)")
    axs.grid(alpha=0.3)
    axs.legend(fontsize=8, loc="upper right")
    hop = int(round(args.nperseg * (1 - args.overlap)))
    fig.suptitle("TSMS CW radar, tone at %+.0f Hz shifted to 0 Hz; Hann STFT %d samples (%.2f ms), "
                 "%d%% overlap, %.0f Hz bins" % (TONE_HZ, args.nperseg, 1e3 * args.nperseg / FS_HZ,
                                                 round(100 * args.overlap), FS_HZ / args.nperseg), fontsize=11)

    out_dir = os.path.dirname(args.output)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    fig.savefig(args.output, dpi=150, bbox_inches="tight")
    settings = {
        "distance_m": args.distance_m,
        "sample_rate_hz": FS_HZ,
        "tone_shift_hz": -TONE_HZ,
        "stft": {"window": "hann (periodic)", "nperseg": args.nperseg, "hop": hop,
                 "overlap": args.overlap, "bin_hz": FS_HZ / args.nperseg,
                 "window_ms": 1e3 * args.nperseg / FS_HZ, "two_sided": True, "padding": "none"},
        "display": {"span_hz": args.span_hz, "db_reference": "per-recording median carrier-bin power",
                    "color_range_db": [vmin, vmax]},
        "pilot_metric": {"near_hz": args.near_hz, "analysis_hz": args.analysis_hz,
                         "note": "pilot values, not the fixed analysis settings"},
        "drone": results[0][0],
        "reference": results[1][0],
    }
    json_path = os.path.splitext(args.output)[0] + ".json"
    with open(json_path, "w") as fh:
        json.dump(settings, fh, indent=2)
    print("wrote %s and %s" % (args.output, json_path))


if __name__ == "__main__":
    main()
