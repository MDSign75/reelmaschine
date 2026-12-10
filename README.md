# ReelMaschine

Windows program that turns a folder of photos into a vertical video for Instagram Reels (1080 × 1920, 30 fps, MP4).
Every photo gets its own camera move, the cuts follow the beat of the music, and an intro and outro show your logo and text.

[Deutsche Beschreibung](README.de.md) · Full manual in German: [LIES_MICH.md](LIES_MICH.md)

## Features

- Smooth camera moves on still photos: zoom in and out, pan, tilt, diagonal. The crop follows the most striking part of the photo, and the motion is computed with sub-pixel precision, so nothing stutters.
- Motion blur from several sub-frames, stronger on fast wipes.
- Transitions: crossfade, slide in four directions, wipe, zoom punch, flash, glitch, burn with light leak. Glow, light leaks, film grain and vignette are computed by the program, no overlay videos needed.
- Cuts on the beat: the program detects the tempo of the music, or you set it by hand. A short pulse zoom on every beat is optional.
- Seven built-in styles (Motorsport, Action, Messe/trade fair, Produkte/products, Werkstatt/workshop, Brakeporn, Show & Shine) plus an empty template. Every effect can be switched on or off per reel and saved as your own style. All values are in `stile.json`.
- Music tab with waveform: pick a section, listen to it, cut it to a new file, detect the tempo in that section.
- Audio effects from FFmpeg filters: low-pass, high-pass, bass, treble, phaser, flanger, chorus, tremolo, echo, simple reverb, loudness normalization.
- Intro and outro with logo, title, subtitle and outro lines, kept in the middle of the frame where Instagram shows no buttons. Optional short caption per photo.
- Window with tabs, or a simple numbered menu in the console.

The user interface and the manual are in German.

## Requirements

- Windows 10 or 11
- Python 3.12 (tested with 3.12.10)
- The packages in `requirements.txt`. FFmpeg comes with `imageio-ffmpeg`.

## Install and start

1. Download the repository as a zip (green "Code" button, "Download ZIP") and unpack it.
2. In that folder run `pip install -r requirements.txt`.
3. Double-click `Fenster starten.bat` for the window, or `start.bat` for the numbered menu.
4. Create a new reel in the window, add photos, choose style and music, build a preview, then the final reel. The video is saved in the folder `ausgabe`.

`python make_testmusik.py` creates a synthetic test beat in the folder `musik` to try things out. It is not music for publishing.

## Your logo

Put your logo as a PNG with transparent background into the folder `marke` and enter it in `marke.json` under `logos`. Each entry appears as a choice in the window. "Kein Logo" shows the texts only. The accent color for subtitle, outro lines and glow is `orange` in `marke.json` (RGB). The included `logo-beispiel.png` is only a placeholder.

## Music and licenses

This program does not include any music. Use only music you have the rights to. For a business account you need a license that allows commercial use, and even then Instagram may flag a track through its own content matching.

## Speed

A finished reel of about 20 seconds takes about 3 minutes on a laptop with an Intel Core i5-5300U. The preview (half size) takes under a minute.

## License

The code is under the MIT license, see `LICENSE`. The Python packages and FFmpeg are installed separately and keep their own licenses.
