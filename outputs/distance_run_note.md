# Distance comparison run note: Inspire 2 vs corner reflector at 4, 10, 16 m, with Mavic 2 Pro control

Run on 14 Nov 2026. Tables: `distance_summary.md`, `distance_per_recording.csv`, `diagnostics.md`. Figures: `distance_comparison.png`, `diag_mean_spectra.png`.

## Commands

```bash
.venv/bin/python cw_distance.py
```

```bash
.venv/bin/python cw_diagnostics.py
```

## Settings, fixed from the 4 m pilot before the comparison

- Drone model: Inspire 2. Reference: Corner Reflector. All 500 recordings per group per distance, none skipped.
- Control: Mavic 2 Pro, processed identically (4,500 files in total). It was added after the first drone-vs-reflector run, to measure the offset between the drone sessions and the reflector session. It is not part of the proposal's criterion.
- Reference tone at +1,024 Hz shifted to 0 Hz. Two-sided periodic-Hann STFT, 2,048 samples, 75% overlap, 32 Hz bins.
- Analysis band: |Doppler| <= 1,000 Hz. Near-zero band: |Doppler| <= 64 Hz (the carrier's Hann main lobe, +/-2 bins).
- Metric: linear STFT power in 64 Hz < |f| <= 1,000 Hz divided by linear STFT power in |f| <= 1,000 Hz.
- Criterion: drone 25th percentile > reflector 75th percentile.

## Result

| Distance | Inspire 2 median (IQR) | Reflector median (IQR) | Mavic 2 Pro control median (IQR) |
|---|---|---|---|
| 4 m | 7.96e-5 (6.82e-5 to 9.04e-5) | 2.10e-6 (1.99e-6 to 2.20e-6) | 1.12e-5 (9.49e-6 to 1.27e-5) |
| 10 m | 5.30e-6 (4.69e-6 to 6.00e-6) | 2.05e-6 (1.95e-6 to 2.14e-6) | 2.08e-6 (1.97e-6 to 2.20e-6) |
| 16 m | 2.35e-6 (2.21e-6 to 2.49e-6) | 1.58e-6 (1.49e-6 to 1.66e-6) | 1.98e-6 (1.88e-6 to 2.08e-6) |

| Distance | Inspire 2 vs reflector | Control vs reflector | Inspire 2 vs control |
|---|---|---|---|
| 4 m | 15.8 dB, met | 7.3 dB, met | 8.5 dB, met |
| 10 m | 4.1 dB, met | 0.1 dB, not met | 4.1 dB, met |
| 16 m | 1.7 dB, met | 1.0 dB, met | 0.7 dB, met |

Each cell is the ratio of medians and whether the first group's 25th percentile exceeds the second group's 75th percentile.

Reading:

- **4 m.** Clear separation. The Mavic 2 Pro also separates from the reflector here because it has its own visible blade lines at 4 m.
- **10 m.** Clear separation. The control sits on the reflector (0.1 dB), so the two sessions share a floor at this distance and the full 4.1 dB is Inspire 2 signature.
- **16 m.** The proposal criterion is met (1.7 dB), but the control, which shows no blade lines, is also 1.0 dB above the reflector. About 0.7 dB is specific to the Inspire 2, and its quartiles clear the control's only narrowly (Q25 2.21e-6 vs Q75 2.08e-6).

Taken literally, the farthest tested distance meeting the proposal criterion is 16 m. The farthest distance where the separation is clearly a drone signature and not a session offset is 10 m.

## Why the 16 m pass should not be read as clear micro-Doppler separation

1. **A drone with no visible signature also passes at 16 m.** Mavic 2 Pro shows no blade lines in its mean spectrum at 10 m or 16 m. At 10 m its fraction equals the reflector's (ratio 0.1 dB, criterion not met). At 16 m it sits 1.0 dB above the reflector and meets the criterion. So about 1 dB of the 1.7 dB Inspire 2 margin at 16 m is not specific to the Inspire 2.
2. **The reflector's own floor moves between distance folders.** Its median is 2.10e-6 at 4 m, 2.05e-6 at 10 m and 1.58e-6 at 16 m, and ranges from about 1.4e-6 to 2.5e-6 across 2 to 30 m (first 100 recordings per folder). That 1 to 2 dB drift is the same size as the 16 m margin.
3. **The Inspire 2 fraction stops falling near 16 m.** It drops from about 8e-4 at 2 m to 2.3e-6 at 16 m, then stays between 1.8e-6 and 2.5e-6 out to 30 m. Beyond 16 m it is at the floor of the drone sessions.
4. **Different sessions.** Reflector files date from Jul 2025 and drone files from Apr 2023, and the reflector's real channel appears to be built from its imaginary channel (see the pilot note). A constant floor offset between sessions cannot be separated from a target effect with this metric alone.

There is still some real signature at 16 m: the Inspire 2 mean spectrum shows small lines near +/-140, +/-280 and +/-420 Hz, a few dB above the floor, that the Mavic 2 Pro and the reflector do not show. Against the Mavic 2 Pro as a same-session control, the Inspire 2 quartiles still do not overlap at 16 m (Q25 2.21e-6 vs Mavic Q75 2.08e-6), by a narrow margin.

## Band sensitivity

Narrowing the analysis band to +/-768 Hz or +/-512 Hz leaves the Inspire 2 verdicts unchanged at all three distances (ratios 16.5 / 4.5 / 1.6 dB and 17.2 / 5.2 / 1.7 dB). At +/-512 Hz the Mavic 2 Pro control no longer passes at 16 m (0.5 dB).

The +/-1,000 Hz band edge touches two features that are not Doppler: a narrow spur at +1,024 Hz Doppler (2,048 Hz raw, the second harmonic of the reference tone) in all targets, and a broad bump around -1,024 Hz Doppler (0 Hz raw, near DC) that is about 4 dB stronger in the drone sessions than in the reflector session. Both are visible in `diag_mean_spectra.png`. A band of +/-768 Hz or narrower excludes them. The main result above keeps the pre-fixed +/-1,000 Hz band; changing it would be a post-hoc choice and should be stated as such if adopted.

## Blade-line spacing (interpretation)

The Inspire 2 lines are spaced about 140 Hz apart and symmetric about zero, steady over the 0.25 s frame. That fits harmonics of a blade-passage rate near 140 Hz (for two-blade props, about 70 rev/s). The 31 ms window is longer than one rotation, so individual blade flashes are not resolved. This has not been checked against the blade-tip model or the radar wavelength yet.
