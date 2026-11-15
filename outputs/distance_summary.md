# Off-zero Doppler energy fraction by distance

Drone: Inspire 2. Reference: Corner Reflector. Control drone: Mavic 2 Pro. Near-zero band +/-64 Hz, analysis band +/-1000 Hz, Hann STFT 2048 samples, 75% overlap.

| Distance | Group | n | Q25 | Median | Q75 | IQR |
|---|---|---|---|---|---|---|
| 4 m | Inspire 2 | 500 | 6.821e-05 | 7.958e-05 | 9.038e-05 | 2.217e-05 |
| 4 m | Corner Reflector | 500 | 1.991e-06 | 2.097e-06 | 2.202e-06 | 2.118e-07 |
| 4 m | Mavic 2 Pro | 500 | 9.486e-06 | 1.124e-05 | 1.274e-05 | 3.249e-06 |
| 10 m | Inspire 2 | 500 | 4.689e-06 | 5.299e-06 | 6.000e-06 | 1.311e-06 |
| 10 m | Corner Reflector | 500 | 1.950e-06 | 2.045e-06 | 2.140e-06 | 1.893e-07 |
| 10 m | Mavic 2 Pro | 500 | 1.974e-06 | 2.079e-06 | 2.202e-06 | 2.282e-07 |
| 16 m | Inspire 2 | 500 | 2.211e-06 | 2.346e-06 | 2.485e-06 | 2.744e-07 |
| 16 m | Corner Reflector | 500 | 1.489e-06 | 1.579e-06 | 1.658e-06 | 1.692e-07 |
| 16 m | Mavic 2 Pro | 500 | 1.883e-06 | 1.977e-06 | 2.079e-06 | 1.958e-07 |

| Distance | Drone Q25 > reflector Q75 | Median ratio (dB) |
|---|---|---|
| 4 m | yes | 15.8 |
| 10 m | yes | 4.1 |
| 16 m | yes | 1.7 |

Farthest tested distance meeting the proposal criterion (drone vs reflector): 16 m.

## Control: Mavic 2 Pro (same sessions as the drone)

| Distance | Control Q25 > reflector Q75 | Control/reflector median (dB) | Drone Q25 > control Q75 | Drone/control median (dB) |
|---|---|---|---|---|
| 4 m | yes | 7.3 | yes | 8.5 |
| 10 m | no | 0.1 | yes | 4.1 |
| 16 m | yes | 1.0 | yes | 0.7 |

The control has its own blade signature at short range (visible lines at 4 m), so a control pass there is a real drone signature. Where the control shows no lines (10 m and beyond), its margin over the reflector estimates the session offset.

Skipped recordings (wrong length or tone not at 1024 Hz): 0.
