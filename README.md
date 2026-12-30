# FDM Print Care

**English** · [Türkçe](README.tr.md)

An [Agent Skill](https://agentskills.io/specification) that helps an AI assistant prepare, check and watch 3D prints without doing anything the user did not agree to.

It is plain Markdown plus small Python scripts, so any assistant that can read files and run Python can use it, not only Claude.

## What is different here

- **Corner lift is measured, not guessed.** Two local vision models missed a clearly lifted corner. `warp_gap.py` finds the dark wedge that opens between the first layer and the part.
- **You can start without a camera.** `check.py` looks at a model or a sliced file and says in plain words whether it is ready to print.
- **Sliced files are read back.** `verify_gcode.py` compares the G-code with what was asked for.
- **Any agent can do the watching.** `watch.py` works with any camera command and any AI model, asks on Telegram and does nothing without an answer.
- **Consent rules are part of the skill.** Starting needs a yes, uncertain problems are asked about, cancelling is never automatic.

## Install

Copy `skills/fdm-print-care` into your assistant's skills folder. For Claude Code that is `~/.claude/skills/` or `.claude/skills/` in a project. Other assistants: point them at `SKILL.md`.

```bash
pip install -r requirements.txt
```

## Start in two minutes, no camera

```bash
python skills/fdm-print-care/scripts/check.py part.stl --material tpu
python skills/fdm-print-care/scripts/check.py plate.gcode.3mf
```

```
OK  Time: 5 h 14 min, filament: 60 g.
OK  Nozzle 230, bed 40 degrees for TPU.
!!  Bed 40 degrees is unusual for TPU (usual: 45 to 62).

Look at these before you print.
```

This is the real file of a print whose corner lifted. The other half of the same case, at 55 degrees and with corner tabs, stayed down.

## Watch a print

```bash
export TELEGRAM_BOT_TOKEN=... TELEGRAM_CHAT_ID=...
python skills/fdm-print-care/scripts/watch.py \
  --frame-cmd "ffmpeg -y -i http://YOUR-CAMERA/stream -frames:v 1 {out}" \
  --filament 13,32,128 --telegram
```

`--filament` is the colour of the loaded filament (R,G,B). Use a Telegram bot made only for this. Add `--pause-cmd "..."` if your printer can be paused from a command; it runs only after you answer "pause".

### Telegram in five steps

1. In Telegram, open **@BotFather**, send `/newbot` and choose a name. It gives you a token.
2. `export TELEGRAM_BOT_TOKEN='your token'`. Treat it like a password.
3. Open your new bot and send it any message.
4. `python skills/fdm-print-care/scripts/watch.py --telegram-setup` prints your `TELEGRAM_CHAT_ID`. Export it too.
5. Add `--test-message` to the watch command. One camera picture should arrive.

Camera commands for a webcam, a network camera or a screen window are in [telegram.md](skills/fdm-print-care/references/telegram.md).

## Limits

- `watch.py` was tested with a fake camera and a fake chat. The idea behind it ran on a real print in the author's own setup, but this script has not paused a real printer yet.

- Built from a few real prints on one Bambu Lab P1P with a 0.4 mm nozzle.
- `warp_gap.py` measures coloured, white and light grey filament. Black and dark grey cannot be measured, and it says so. Mid grey needs good light. White and grey were tested by recolouring frames of a real blue print: lifted corner 2 of 2, false alarms on the healthy part 0 of 21. It has not seen a real white print yet. It was set up for the P1P camera's view; from other angles it can miss some lifts. It was tuned on one real lifted corner; lift below roughly 2 mm, or behind the tool head, can be missed. On a real print it also missed a small gap that opened in the middle of an edge while the corner stayed down.
- `pause_button.py` knows the current Bambu Studio layout at 100 % window scale. It returns nothing when unsure.
- Not affiliated with Bambu Lab. Do not leave a printer unattended because of this skill.

## Tests

```bash
python tests/test_all.py
```

## License

MIT
