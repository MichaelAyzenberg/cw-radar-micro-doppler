# Micro-Doppler Separation Across Distance

RADAR Principles (0510-7204-01), Part B project, Group 016.

Question: at which of 4, 10 and 16 m does the fraction of Doppler energy outside a near-zero band separate a hovering drone (DJI Inspire 2) from a stationary corner reflector, in the TSMS-Drone CW radar recordings (Han and Jung 2026)?

## Setup

The raw data is not in this repository. Put the dataset distance folders (`2m`, `4m`, ... `30m`) in the repository root, so that this path exists:

```
4m/Inspire 2/Raw File/Inspire 2_4m_001.mat
```

Then, from the repository root (Python 3.9 or newer):

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Scripts

Run them from the repository root, in this order. Each writes into `outputs/`.

| Script | What it does |
|---|---|
| `cw_pilot.py` | One drone and one reflector recording: side-by-side spectrogram and a JSON summary. Also holds the shared loader, tone shift, STFT and metric functions. |
| `cw_distance.py` | Off-zero fraction for all 500 recordings per target at 4, 10 and 16 m; median, IQR and the Q25 > Q75 criterion. |
| `cw_diagnostics.py` | Band sensitivity (±1000, ±768, ±512 Hz) and mean spectra. |
| `cw_model_check.py` | Blade-tip model check from 4 Hz full-frame spectra. |
| `web/build_page.py` | Rebuilds the explainer page `web/micro_doppler_explainer.html`. Needs the outputs of the scripts above. |

```bash
.venv/bin/python cw_pilot.py "4m/Inspire 2/Raw File/Inspire 2_4m_001.mat" "4m/Corner Reflector/Raw File/Corner Reflector_4m_001.mat" --distance-m 4 --output outputs/pilot_4m.png
```

```bash
.venv/bin/python cw_distance.py
```

```bash
.venv/bin/python cw_diagnostics.py
```

```bash
.venv/bin/python cw_model_check.py
```

```bash
.venv/bin/python web/build_page.py
```

## Fixed processing settings

- Sample rate 65,536 S/s, 16,384 complex samples per recording (0.25 s).
- The 1,024 Hz reference tone is shifted to 0 Hz before analysis.
- STFT: periodic Hann, 2,048 samples, 75% overlap, 32 Hz bins.
- Off-zero fraction = power in 64 Hz < |f| <= 1,000 Hz divided by power in |f| <= 1,000 Hz.
- Reflector files are MAT v7.3 (read with h5py); drone files are MAT v5 (read with scipy).

## Results so far

The committed `outputs/` folder holds the results from the 14 Nov 2026 runs, so a rerun can be compared against them. Start with:

- `outputs/pilot_4m_run_note.md`
- `outputs/distance_run_note.md` and `outputs/distance_summary.md`
- `outputs/diagnostics.md`
- `outputs/model_check_run_note.md`

Project brief: `Project B/TSMS_Project_Handoff.md`.
