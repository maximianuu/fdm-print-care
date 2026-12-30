---
name: fdm-print-care
description: Prepare, check and watch FDM 3D prints safely. Use when the user wants to print an STL/3MF, asks how long or how many grams a print takes, reports a failed print (lifted corner, warping, stringing, layers splitting, tight fit), wants a running print watched, or asks to pause it. Measures the model, picks settings by material, adds corner tabs, reads the sliced G-code back to verify it, measures corner lift from camera frames, and never starts, pauses or cancels a print without the user's consent.
license: MIT
compatibility: Python 3.9+ with numpy, pillow, trimesh, shapely, manifold3d, scipy and networkx. Slicing notes were tested with Bambu Studio on macOS and a Bambu Lab P1P; measuring, tabs and image checks do not depend on the printer.
metadata:
  version: "0.2.0"
---

# FDM print care

Let scripts do the arithmetic and let the user make the decisions. Do not invent temperatures, times or weights: take them from `references/materials.md` and from the sliced file.

## 0. The short way, no camera needed

`python scripts/check.py FILE` answers "is this ready to print?" in plain words, for a model (`part.stl --material tpu`) or a sliced file (`plate.gcode.3mf`). Add `--lang tr` for Turkish. Exit code 0: nothing found, 1: show the user the lines that start with `!!`. Start new users here; the camera and Telegram can come later. It does not replace the comparison in step 2: it knows usual temperatures, not what the user asked for.

## 1. Before slicing

1. Find out the material that is loaded and the printer model. If the user did not say, state your assumption.
2. `python scripts/measure.py part.stl --bed 256 256 256`: size, watertight or not, whether it fits, overhang area, bed contact.
   - Does not fit: say so and offer to split it. Never scale silently; scaling ruins fits.
   - Not watertight: warn before slicing.
3. Pick settings from `references/materials.md`. If an earlier print failed, apply `references/troubleshooting.md` first.
4. For TPU, for flat parts longer than about 160 mm (100 mm in PETG), or after a lifted corner: `python scripts/corner_tabs.py part.stl part_tabs.stl`. Turn the slicer's brim off when you use tabs.

## 2. After slicing

Read the G-code back. Slicer command lines can drop settings without an error.

`python scripts/verify_gcode.py plate.gcode.3mf --expect '{"nozzle_temperature": 235, "textured_plate_temp": 55, "wall_loops": 3, "enable_support": 1}' --bed 256 256`

Any mismatch: do not hand the file over. Report time and grams from this output, never from memory. For Bambu Studio see `references/bambu-studio.md`; it covers settings that reset when a sliced file is opened.

## 3. Starting a print needs a yes

Ask every time, and name: file, time, grams, material, nozzle and bed temperature, and "is the bed empty and clean?". A question ("how long would it take?") is not a request to print. If sending fails, say why and stop. Do not retry blindly: a second click can start a second job.

## 4. Watching a print

`scripts/watch.py` does the looking, the measuring and the asking. Two ways to use it:

- You have a scheduler: run it with `--once` every few minutes and act on the exit code (0 nothing seen, 10 suspicious, 20 cannot see). On 10, look at the frame yourself, then ask the user.
- You do not: start it with `--telegram`. It sends the picture, waits for "pause" or "keep going", and runs `--pause-cmd` only after "pause".

First time with Telegram: read `references/telegram.md` and guide the user through it. The user creates the bot and puts the token into the environment; never ask for the token in chat.

It needs one command that saves a camera picture (`--frame-cmd`). Ask the user how their camera can be read; do not weaken the printer's security to get a picture. `--judge-cmd` connects any AI model that can look at a frame.

Rules behind it:

- Look every 3 minutes during the first 10 layers, then about every 12 minutes. Most failures start on the first layers.
- Read numbers (layer, percent, temperatures) from the printer software, not from a vision model's impression of a whole window.
- Corner lift: `python scripts/warp_gap.py frame.jpg --filament 13,32,128`. In our test, two local vision models called a clearly lifted corner "fine", and a more pointed question made them accuse a healthy part. Measure it instead. Coloured, white and light grey filament work; `null` means it cannot measure (black, dark grey, too little light), so tell the user and do not report "fine". The script can still miss lift: see the limits in the README.
- Spaghetti: a vision model can judge it. In our small test (6 generated spaghetti frames, 24 healthy ones, 16 of them real) two local models found all six with no false alarm. Ask for one JSON verdict and take three frames about 20 seconds apart. The tool head often hides the part, so require two of three.
- Detached part: the same models found only 1 of 3. If the part cannot be seen in three frames after the first layers, ask the user.
- The camera view may close by itself after a while. "No picture" is not "all is well": tell the user you cannot see.

## 5. Pausing

Read `references/pausing.md` before touching a control.

- Lifted corner, layer shift, anything uncertain: send the frame, ask, and do nothing until the user answers.
- Pause without asking only if the user turned that on beforehand, and only for spaghetti in two consecutive frames.
- Never cancel. Pausing can be undone; cancelling cannot.
- If the user said "don't stop this print", that overrides every automatic rule for that print.
