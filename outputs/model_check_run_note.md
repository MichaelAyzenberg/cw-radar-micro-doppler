# Blade-tip model check: Inspire 2

Run on 14 Nov 2026. Figure: `model_check.png`. Numbers: `model_check.json`.

```bash
.venv/bin/python cw_model_check.py
```

## Inputs to the model

| Quantity | Value | Source |
|---|---|---|
| CW carrier | 2.495 GHz, wavelength 0.1202 m | Han and Jung 2026, CW radar section |
| Propeller | 1550T, 15 inch diameter, blade length L = 0.1905 m, 2 blades | DJI Inspire 2 propeller spec |
| Hover height | 1.5 m, facing the sensors | Han and Jung 2026 |
| Spectrum | full 0.25 s frame, Hann, 4 Hz bins, tone shifted to 0 Hz | this project |

Model, for a blade seen in the rotor plane (Chen et al. 2006): blade-passage rate f_bp = 2 f_rot, tip speed v_tip = 2 pi L f_rot, maximum Doppler f_max = 2 v_tip / lambda.

## What was measured and how it compares

| Check | Measured | Model or expectation | Agreement |
|---|---|---|---|
| Blade-passage rate | median 136 Hz (IQR 136 to 138 Hz, 1,000 recordings at 2 m and 4 m) | used as the model input: f_rot = 68 rev/s (4,080 rpm), v_tip = 81 m/s | input |
| Hover rotor speed from thrust | 136 Hz | 105 to 135 Hz blade passage, from T = C_T rho n^2 D^4 with C_T 0.09 to 0.12 and mass 3.44 to 4.25 kg | at the upper edge of a rough estimate |
| Maximum Doppler | rotor energy drops to within 6 dB of the floor at 1,400 Hz (2 m, 100 Hz steps) | f_max = 1,355 Hz | within one 100 Hz step |
| Fall-off with distance | -35 dB per decade over 2 to 10 m | -40 dB per decade (two-way echo, R^-4) | close, somewhat shallower |

The 1,355 Hz prediction uses only the measured line spacing, the blade length and the wavelength, so its match with the measured spectral edge is an independent check. It also rules out the alternative reading that 136 Hz is the rotation rate itself: that would put f_max near 2.7 kHz and the rotor speed at twice the thrust estimate.

The blade-passage rate is read from its second harmonic (strongest line in 232 to 280 Hz, halved), because the fundamental sits next to an unrelated line at 143 Hz (see below).

## Limits of the check

- The thrust coefficient range is my assumption for a 15x5 propeller, not a measured value, and the drone's actual take-off mass is unknown. That row is an order-of-magnitude check only.
- The radar height is not stated in the paper. The model assumes the line of sight lies in the rotor plane. A 1 m height offset at 4 m would lower f_max by about 3%.
- The four rotors turn at slightly different speeds, so higher harmonics split and smear. The lines are not resolved into individual rotors here.
- The -35 dB per decade slope depends on the floor estimate (mean of the 26 to 30 m spectra) and on the receiver's automatic gain control, with the carrier used as the reference.
- The 31 ms STFT window in the main analysis is longer than one blade-passage period (7.4 ms), so blade flashes are not resolved in time; the signature appears as lines.

## A second, non-rotor line family

The Inspire 2 recordings also contain narrow lines at multiples of 71.4 Hz (a 14 ms period), visible out to at least 3 kHz. They are not rotor lines: they stay sharp at the 35th harmonic and sit at the same frequency in every recording, while the rotor lines wander by several Hz. The Mavic 2 Pro shows the same kind of comb at multiples of 100 Hz (10 ms). The reflector shows neither.

- The line at 71 Hz is one of the strongest features: about -43 dBc at 2 m, comparable to the strongest rotor line.
- These lines fall off with distance at -31 to -32 dB per decade, similar to the rotor lines, so the distance trend alone does not show whether they are a modulated echo or a direct emission.
- The cause is not identified. A fixed 14 ms or 10 ms period suggests drone electronics or its radio-link framing, which operates near the radar's 2.495 GHz carrier. That is a hypothesis.

Effect on the project metric (off-zero fraction, 64 to 1,000 Hz): the comb bins hold about 22% of the Inspire 2 off-zero power at 4 m and 10 m, against 12% of the bins. So roughly four fifths of the measured off-zero energy at those distances is rotor lines, and the comb adds about 1 dB. At 16 m the comb share (13%) equals its bin share, meaning it is at the floor. The 4 m and 10 m separation results do not depend on the comb, but the report should say that the metric counts all drone-specific off-zero energy, not blade micro-Doppler alone.

## Consequence for the analysis band

The model puts the rotor energy inside about +/-1.36 kHz. The fixed +/-1 kHz analysis band therefore captures most of it and stays clear of the image line at -2,048 Hz.
