# Pausing safely

On the Bambu Studio device page, pause (orange, two bars) and cancel (red square) sit about 35 pixels apart. A wrong click destroys the print.

1. Read the screen. Continue only if a print is running and its name is the one the user agreed to.
2. `python scripts/pause_button.py screenshot.png` returns the button's place, or nothing. It needs two orange bars with a gap and the red square to the right. No result: do not click, tell the user.
3. Bring the window to the front, take two more screenshots, and require the same place in both. Any dialog on top: stop.
4. Click once. Confirm from the screen that the status changed to paused. If you cannot confirm, say so; do not click again.
5. Tell the user how to resume. A long pause can leave a visible line on the part.

## Asking

Send the frame with the question. Make the answer words unambiguous ("pause" / "keep going"). A bare "yes" in a chat that also controls other things may trigger something else. No answer means no action. After "keep going", do not ask about the same thing again during that print.
