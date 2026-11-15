# Micro-Doppler Separation Across Distance

RADAR Principles (0510-7204-01), Part B project, Group 016: Michael Ayzenberg and Yakov Danishevsky.

Question: at which of 4, 10 and 16 m does the fraction of Doppler energy outside a near-zero band separate a hovering drone (DJI Inspire 2) from a stationary corner reflector, in the TSMS-Drone CW radar recordings (Han and Jung 2026)?

## Language and packages

- Python 3 only. Tested with Python 3.9.6 on macOS; nothing in the code needs a newer version.
- Analysis: `numpy`, `scipy`, `matplotlib`, `h5py` (tested with 2.0.2, 1.13.1, 3.9.4, 3.14.0).
- Report and status PDFs only: `reportlab` 4.2.5, `pyphen`, and the Times New Roman fonts that ship with macOS.

All processing code in this repository is our own. SciPy and h5py are used only to read the MATLAB files; the STFT and the metric are written directly in NumPy (`cw_pilot.py`).

## Data

The raw data is too large to include (500 recordings per target per distance). Download the CW radar raw files of the TSMS-Drone dataset from Figshare, https://doi.org/10.25452/figshare.plus.30027313, and put the distance folders (`2m`, `4m`, ... `30m`) in the repository root, so that this path exists:

```
4m/Inspire 2/Raw File/Inspire 2_4m_001.mat
```

## Setup

From the repository root:

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r requirements.txt
```

## How to run

Run from the repository root, in this order.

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

```bash
.venv/bin/python report/make_figures.py
```

```bash
.venv/bin/python report/build_report.py
```

```bash
.venv/bin/python report/build_status.py
```

## Which script produces what

| Script | Reads | Writes |
|---|---|---|
| `cw_pilot.py` | two `.mat` files | `outputs/pilot_4m.png`, `outputs/pilot_4m.json`. Also holds the shared loader, tone shift, STFT and metric functions used by every other script. |
| `cw_distance.py` | all recordings at 4, 10, 16 m (Inspire 2, Corner Reflector, Mavic 2 Pro) | `outputs/distance_per_recording.csv`, `distance_summary.csv`, `distance_summary.md`, `distance_comparison.png` |
| `cw_diagnostics.py` | same recordings | `outputs/diagnostics.md` (band sensitivity ±1000, ±768, ±512 Hz), `outputs/diag_mean_spectra.png` |
| `cw_model_check.py` | Inspire 2 and reflector recordings, 2 to 30 m | `outputs/model_check.json`, `outputs/model_check.png` |
| `web/build_page.py` | raw recordings and the outputs above | `web/page_data.json` (spectra and medians used by the figures), `web/micro_doppler_explainer.html` |
| `report/make_figures.py` | `outputs/distance_per_recording.csv`, `outputs/model_check.json`, `web/page_data.json` | `report/figures/fig1` to `fig5` and the slide figures |
| `report/build_report.py` | `report/figures`, `outputs/distance_summary.csv`, `outputs/model_check.json` | `submission/Project016_Final_Report.pdf` |
| `report/build_status.py` | `report/figures` | `submission/Project016_Status1.pdf`, `submission/Project016_Status2.pdf` |

Figures and tables of the final report:

| Report item | Drawn by | Numbers computed by |
|---|---|---|
| Fig. 1, spectrogram pair at 4 m | `report/make_figures.py` | `web/build_page.py` (same functions as `cw_pilot.py`) |
| Fig. 2, mean spectra at 4, 10, 16 m | `report/make_figures.py` | `web/build_page.py` |
| Fig. 3, box plot; Tables I and II | `report/make_figures.py`, `report/build_report.py` | `cw_distance.py` |
| Fig. 4, trends with distance | `report/make_figures.py` | top: `web/build_page.py`; bottom: `cw_model_check.py` |
| Fig. 5, fine spectrum at 2 m; Table III | `report/make_figures.py`, `report/build_report.py` | `web/build_page.py`, `cw_model_check.py` |
| Band sensitivity (Section IV-D) | text | `cw_diagnostics.py` |

`report/build_report.py` checks the decibel values quoted in the text against `outputs/distance_summary.csv` and `outputs/model_check.json` and stops if they disagree.

## Fixed processing settings

- Sample rate 65,536 S/s, 16,384 complex samples per recording (0.25 s).
- The 1,024 Hz reference tone is shifted to 0 Hz before analysis.
- STFT: periodic Hann, 2,048 samples, 75% overlap, 32 Hz bins.
- Off-zero fraction = power in 64 Hz < |f| <= 1,000 Hz divided by power in |f| <= 1,000 Hz.
- Criterion: drone 25th percentile above reference 75th percentile.
- Reflector files are MAT v7.3 (read with h5py); drone files are MAT v5 (read with scipy).

## Results and documents

- `submission/`: final report, status reports #1 and #2.
- `slides/`: source of the presentation deck (HTML slides, one file per slide).
- `outputs/`: results of the 14 Nov 2026 runs with run notes (`pilot_4m_run_note.md`, `distance_run_note.md`, `diagnostics.md`, `model_check_run_note.md`), so a rerun can be compared against them.
- `web/micro_doppler_explainer.html`: step-by-step explainer page.
- `Project B/TSMS_Project_Handoff.md`: project brief.

The report layout follows the IEEE conference format (US Letter, two columns, Times 10 pt) and is typeset with ReportLab, because no LaTeX installation was available on the build machine.
