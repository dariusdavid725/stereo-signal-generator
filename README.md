# Stereo Signal Generator

A Windows desktop signal generator for testing stereo inputs, comparing oscilloscope traces and exploring Lissajous figures. A single WASAPI stream carries channel A on the left and channel B on the right. No microcontroller is required to run the app.

![Time-domain traces and XY preview for a 1 kHz and 500 Hz sine pair](interface.png)

## Run on Windows

Use Python 3.13 with Tkinter and a stereo output. In PowerShell, run these commands from the repository folder.

~~~powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe generator.py
~~~

For a desktop shortcut, run the included script after installation. It points to the local virtual environment. Run it again if you move the folder.

~~~powershell
.\create-shortcut.ps1
~~~

## First measurement

1. Connect the stereo output to two audio inputs and start with the system volume low. Check the selected output before pressing **Start**.
2. Select **Oscilloscope** to generate 1 kHz on A and 500 Hz on B. Both channels start at 10% of digital full scale.
3. Select **XY Circle** and set equal amplitudes for a 90° phase difference. On an XY scope with identical axis scales the ideal trace is a circle.
4. Press **Esc** or **Stop** to end playback. Use **Refresh** while stopped if you have changed devices.

## Controls

Each channel has a mute switch, a waveform selector and independent frequency (20 Hz to 10 kHz), peak amplitude (0 to 100%) and phase (−180° to +180°) controls. Use the sliders or enter a value and press Enter. Presets select sine waves and set frequency and phase while preserving amplitude and mute settings.

| Preset | Left / X | Right / Y | Right phase |
| --- | ---: | ---: | ---: |
| Oscilloscope | 1000 Hz | 500 Hz | 0° |
| XY Circle | 1000 Hz | 1000 Hz | 90° |
| In Phase | 1000 Hz | 1000 Hz | 0° |
| Opposite Phase | 1000 Hz | 1000 Hz | 180° |
| Figure Eight | 500 Hz | 1000 Hz | 0° |
| 2:3 Ratio | 600 Hz | 900 Hz | 0° |

## Measurement limits

The display previews the mathematical waveforms with a shared vertical scale. It does not sample the physical output. Voltage depends on the sound card, system volume and load. Measure voltage separately if you need a value in volts. Square, triangle and sawtooth generation is not band-limited, so harmonics above Nyquist can alias. Use sine waves for frequency and phase checks.

## Tests

Run the following command to verify frequency, amplitude, block continuity, quadrature, waveform bounds, muting and stopping without playing audio.

~~~powershell
.\.venv\Scripts\python.exe -m unittest -v
~~~
