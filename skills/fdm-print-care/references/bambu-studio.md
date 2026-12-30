# Bambu Studio notes

Seen with the 2026 macOS version. Check again on yours.

- **Settings reset on open.** A sliced `.gcode.3mf` that still contains the model geometry opens as a project and falls back to system presets. Run `python scripts/strip_geometry.py in.gcode.3mf out.gcode.3mf` first, then compare grams in the send dialog with the sliced file.
- **Profiles use `inherits` and `include`.** When you flatten the JSON profiles for the command line, follow both. Missing `include` gives a generic start G-code instead of the printer's own.
- **`open -a` can start a second copy.** If the program is running, open the file from its File menu.
- **The send dialog is the last check.** File name, grams, printer model and loaded filament must match. Unknown warning: stop and show it.
- **The camera view closes after inactivity.** Long prints lose the picture until someone presses play.
- **Dark mode breaks naive text recognition.** On macOS the window follows the system theme, so grey labels fade in the evening. Invert and stretch the contrast before OCR, and never close a watch because of one misread name.
- **Direct control over the network** needs the printer's Developer Mode, which weakens its protection. That is the user's decision; do not switch it on to make your work easier.
