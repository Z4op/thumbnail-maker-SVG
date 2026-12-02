# Episode Cover Generator

A simple desktop GUI (PyQt6) to batch-generate episode thumbnails from a single SVG template, and convert them to PNG.

## What is this?

A small user interface that generates multiple thumbnails from one SVG file.

The idea is simple: you take your SVG cover, open it with a text editor, and find the text element that shows the episode number. Then you add the attribute `id="ep_number"` to it, so the script can find it and replace its text for every episode:

```xml
<text id="ep_number">Episode 1</text>
```

That's the only thing your template needs. The app takes care of the rest.

## How it works

1. **Select the SVG template file** in the first field.
2. **Choose the output folder for the SVG files** in the second field.
3. **Choose the output folder for the PNG files** in the third field.
4. **Pick the range of episodes** (from/to) and the **prefix** that will be placed in front of the episode number on the thumbnail (e.g. `Episode ` → `Episode 12`).
5. Press **Generate covers**: you get both the SVG and the PNG thumbnail for every episode in the range.

Files are named `episode_01.svg` / `episode_01.png`, `episode_02.svg` / `episode_02.png`, and so on.

## Requirements

- Python 3.9+
- PyQt6
- cairosvg

## Installation

```bash
pip install PyQt6 cairosvg
```

On Arch-based systems (CachyOS, Manjaro, ...) you can install PyQt6 from the official repos instead:

```bash
sudo pacman -S python-pyqt6
pip install cairosvg
```

## Usage

```bash
python cover_generator.py
```

## Features

- Batch generation: one run produces all episodes in the range
- Separate output folders for SVG and PNG
- Custom episode prefix
- Real-time progress bar and log
- Stop button to interrupt the job at any time
- Safe shutdown: closing the window while generating stops the job gracefully

<img src="UI.png" width="640" alt="Screenshot of the app">
