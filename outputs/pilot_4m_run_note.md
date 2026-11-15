# Pilot run note: 4 m matched pair

Run on 14 Nov 2026. Figure: `outputs/pilot_4m.png`. Machine-readable settings: `outputs/pilot_4m.json`.

## Command

```bash
.venv/bin/python cw_pilot.py "4m/Inspire 2/Raw File/Inspire 2_4m_001.mat" "4m/Corner Reflector/Raw File/Corner Reflector_4m_001.mat" --distance-m 4 --output outputs/pilot_4m.png
```

Environment: `.venv` built from `/usr/bin/python3` (3.9.6) with numpy 2.0.2, scipy 1.13.1, matplotlib 3.9.4, h5py 3.14.0 (`requirements.txt`). The handoff asks for Python 3.10+; none is installed, and the script runs unchanged on 3.9. The Anaconda Python 3.7 on this machine segfaults when importing matplotlib, so it is not used.

## Inputs

| Role | File | Target | Distance | Index | MAT format |
|---|---|---|---|---|---|
| Drone | `4m/Inspire 2/Raw File/Inspire 2_4m_001.mat` | Inspire 2 | 4 m | 001 | v5 |
| Reference | `4m/Corner Reflector/Raw File/Corner Reflector_4m_001.mat` | Corner Reflector | 4 m | 001 | v7.3 (HDF5) |

Selection rule: first drone folder in alphabetical order (Inspire 2), recording index 001 for both targets. The dataset holds 500 recordings per target per distance (2 m to 30 m in 2 m steps, 4 drones plus the reflector).

## Verified data facts

- **Variable.** Each file holds one variable, `data`, complex double, 16,384 samples (16384x1 in the drone files, 1x16384 in the reflector files). This matches the paper (0.25 s at 65,536 samples/s). The sample rate itself is not stored in the files; it is taken from the paper and is consistent with the tone landing at exactly 1,024 Hz.
- **Reference tone.** The strongest line in the unshifted FFT is at **+1,024 Hz** in every file checked (2 recordings each of all 5 targets at 4 m). Both recordings are multiplied by exp(-j 2 pi 1024 n / fs), so 0 Hz on the plots is zero Doppler.
- **Two file formats.** All 7,500 reflector files are MAT v7.3 created Jul 2025; all drone files are MAT v5 created Apr 2023. The loader reads both (h5py and scipy.io).

## Processing settings (pilot choices)

- Two-sided STFT, periodic Hann window, 2,048 samples (31.25 ms), 75% overlap (hop 512), 32 Hz bins, no padding, 29 frames.
- Display span +/-1 kHz, shared time and Doppler axes, shared colour scale 0 to -100 dB.
- dB reference: each recording's own carrier (zero-Doppler bin, median over time). Raw RMS is 0.317 (drone) and 0.301 (reflector), so the two carriers differ by about 0.4 dB.

## Observations

- **Reflector.** Energy concentrates in the zero-Doppler line (the 3-bin Hann main lobe). Away from it the spectrum is a smooth floor falling from about -64 dBc next to the carrier to about -74 dBc at +/-1 kHz, with no line structure.
- **Drone.** Same carrier line, plus off-zero energy on both sides: 10 to 25 dB above the reflector between roughly 100 and 800 Hz, with peaks near +/-130, +/-280, +/-420, +/-560 and +/-700 Hz (strongest about -47 dBc near +/-280 Hz). The lines are steady in time across the 0.25 s frame.
- **Interpretation (not yet tested).** Evenly spaced lines about 140 Hz apart fit a periodic blade modulation that the 31 ms window cannot resolve in time, so it shows up as harmonics of the blade-passage rate instead of individual blade flashes. A shorter window would be needed to see flashes.
- **Pilot metric.** With a +/-64 Hz near-zero band and +/-1 kHz analysis band, the off-zero energy fraction is 8.3e-5 (drone) and 2.5e-6 (reflector), a factor of about 33. The fraction is tiny for both because the carrier holds nearly all the power.
- **Display span.** At +/-1 kHz the drone is still about 8 dB above the reflector. A 40-recording average puts the two within 2 dB of each other between 1 and 2 kHz, so the structure is mostly contained, but the analysis bandwidth should be decided with a wider look.

## Issues that affect the comparison

1. **The reflector and drones were recorded in different sessions** (2025 vs 2023, different file formats). Any difference in the off-zero floor may partly reflect the session, not the target.
2. **The reflector's real channel looks synthesised.** In the reflector file the imaginary part is quantised (239 distinct values) and the real part is not; the real part matches minus the Hilbert transform of the imaginary part (correlation -0.9999). The drone files have both channels quantised like a true I/Q capture. The reflector signal is therefore analytic by construction. Inside +/-1 kHz this does not change the picture, but it is a processing difference between the two groups.
3. **Image tone.** Some drone files show an I/Q image line at -1,024 Hz raw (about -38 dBc), which lands at -2,048 Hz Doppler after centering. It is outside the +/-1 kHz span but must stay outside any wider analysis band.
4. **One pair only.** This checks the workflow. Separation across distance needs the repeated recordings.
