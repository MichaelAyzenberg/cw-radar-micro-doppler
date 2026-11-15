# TSMS CW radar project handoff

**Course** RADAR Principles, 0510-7204-01, Part B  
**Group 016** Michael Ayzenberg and Yakov Danishevsky  
**Proposal title** Micro-Doppler Separation Across Distance

## First task for Codex or Claude

The extracted TSMS CW raw recordings are already available on my computer. Start by locating the existing .mat files in the open project folder or the dataset folder I provide. Identify one hovering-drone recording and one stationary corner-reflector recording, both at 4 m, and run the pilot on that pair. Produce a side-by-side Doppler spectrogram, record the processing settings, and explain what the pair shows. Use Python and keep the workflow runnable from the project folder.

## Project question

At which of the tested distances (4, 10, and 16 m) does the fraction of Doppler energy outside a fixed near-zero band separate repeated measurements of one hovering-drone model from those of a stationary corner reflector?

A hovering drone's body can have almost zero line-of-sight velocity, placing its return near stationary clutter. Its spinning blades can contribute energy away from zero Doppler. A simple blade-tip model explains that signature. The project deliverable is measured separation across distance. The distance comes from the dataset labels.

## Inputs and setup

- **Existing data.** Check the accessible workspace for the extracted CW **Raw File** folders. If there are multiple valid pairs, choose one reproducibly and report the two paths. Keep the original filenames and record the target, distance, and recording index. Use the same drone model when expanding to 10 and 16 m.
- **Data access.** If the files are outside the accessible workspace, ask me for the location of the extracted data. In a hosted session that cannot access my computer, ask me to attach only the two 4 m .mat files.
- **Optional starter.** If TSMS_CW_Pilot.zip is present, extract it and reuse cw_pilot.py, requirements.txt, and the README. It was tested on synthetic signals. Check the loader and tone convention against the real TSMS recordings.
- **Python setup.** Use Python 3.10+ with NumPy, SciPy, and Matplotlib. For a new local workspace on macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install numpy scipy matplotlib
```

## Execute and verify the pilot

1. **Inspect the recordings.** Confirm the dataset paths and labels. Inspect the MAT variable names, dimensions, and types before selecting the complex I/Q vector. The paper describes 16,384 complex samples at 65,536 samples/s per CW frame (0.25 s). Check the actual inputs and note any differences. If the loader cannot read the MAT version, identify the format before changing the loader.
2. **Verify zero Doppler.** Inspect the unshifted spectrum of the reflector and confirm where the stationary reference appears. The paper specifies a 1,024 Hz baseband tone. Use the observed convention and the authors' sample code to determine the required shift. Apply the same centering to both recordings so their Doppler axes stay comparable.
3. **Plot both records.** Start with a two-sided STFT using a 2,048-sample Hann window and 75% overlap (31.25 ms window and 32 Hz FFT bin spacing). Start with a ±1 kHz display span and broaden it if relevant structure reaches an edge. Use shared time and Doppler axes and a shared dB color scale. Label the source files and the known distance. Treat these settings as pilot choices.
4. **Report what the data show.** Does the reflector concentrate near zero? Does the drone show additional off-zero structure? Flag leakage, clutter, gain differences, or a noise floor if they affect the comparison. One pair checks the workflow. Separation across distance requires repeated trials.

### Pilot deliverables

- A runnable Python script with a command that takes the two input file paths.
- A PNG with the two measured spectrograms side by side.
- A short run note with exact input filenames, selected MAT variables, verified sample rate and reference convention, STFT settings, and observations. Include any issue that prevents a measured result.

If the starter is available, run it with the actual paths after checking its assumptions. These paths are examples:

```bash
python cw_pilot.py "/path/to/drone_4m_001.mat" "/path/to/reflector_4m_001.mat" --distance-m 4 --output outputs/pilot_4m.png
```

## After the pilot

Choose a fixed analysis bandwidth and a fixed near-zero band using the pilot. Document both before comparing repeated recordings. For each recording, sum linear STFT power outside the near-zero band but inside the analysis bandwidth, then divide by total linear STFT power inside the analysis bandwidth. Apply the same settings to both targets at every distance. Report the number of recordings and the median and interquartile range for each group. The proposal's criterion is that the drone's 25th percentile exceeds the reflector's 75th percentile at a tested distance. Report the farthest tested distance meeting that criterion, if any.

| Date | Milestone |
|---|---|
| 9 Dec 2026 | Status #1 with one matched pair of measured spectrograms |
| 6 Jan 2027 | Status #2 and slides with the distance comparison and interpretation |
| 21 Jan 2027 | Final report and reproducible code |

## References

- [TSMS-Drone dataset on Figshare](https://doi.org/10.25452/figshare.plus.30027313)
- [Authors' CW MATLAB processing example](https://ndownloader.figshare.com/files/57677974)
- [Han and Jung, TSMS acquisition and processing paper](https://doi.org/10.1038/s41597-026-06802-6)
- [Chen et al., radar micro-Doppler theory](https://doi.org/10.1109/TAES.2006.1603402)
