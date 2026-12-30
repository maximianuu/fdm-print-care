# Setting up Telegram (once, about 3 minutes)

The user does this. The token works like a password: do not ask for it in chat, do not print it, do not put it into a file that is shared.

1. In Telegram, open **@BotFather** (blue check mark) and send `/newbot`. Choose a name and a username that ends in `bot`.
2. BotFather answers with a token. In the terminal: `export TELEGRAM_BOT_TOKEN='the token'`
3. Open the new bot in Telegram and send it any message. A bot cannot write to someone who has not written to it first.
4. `python scripts/watch.py --telegram-setup` prints `TELEGRAM_CHAT_ID=...`. Export that line too. Only messages from this chat are accepted.
5. Test the camera and the chat together: add `--test-message` to the watch command. One picture should arrive.

Use a bot made only for this. If another program reads the same bot, answers get lost.

## The camera command

`--frame-cmd` is any command that saves one picture to `{out}`:

- Webcam on a Mac: `ffmpeg -y -f avfoundation -framerate 30 -i 0 -frames:v 1 {out}`
- Webcam on Linux: `ffmpeg -y -f v4l2 -i /dev/video0 -frames:v 1 {out}`
- Network camera, or an old phone with an IP camera app: `ffmpeg -y -i http://ADDRESS/video -frames:v 1 {out}`
- The printer software's camera window on a Mac: `screencapture -x {out}` with `--crop x,y,w,h` around the picture. The window must stay visible.

Point the camera at the front corner of the part, slightly from above, and keep it still.
