---
name: edit-video
description: Edit or convert a video or audio file that is on the user's computer. Use when the user asks to trim or cut a clip, convert to MP3 or another format, compress or shrink a video, resize it to 9:16, 1:1 or 16:9, make a GIF, save a frame or thumbnail, or check a file's duration and resolution. Works on local files only, not web links.
---

# Edit video and audio files

Run the bundled script. It calls `ffmpeg` on the user's computer, never overwrites a file, and prints JSON.

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/edit-video/scripts/video.py" <command> "<input file>" [options]
```

| The user wants | Command and options |
| --- | --- |
| Duration, size, resolution | `info FILE` |
| Cut a clip | `trim FILE --start 0:05 --end 0:20` |
| Audio as MP3 | `mp3 FILE [--quality standard\|high\|best] [--start T --end T]` |
| Smaller file | `compress FILE [--level light\|medium\|strong]` (default medium) |
| Change shape | `resize FILE --ratio 9:16\|1:1\|16:9 [--mode pad\|crop]` (default pad) |
| Animated GIF | `gif FILE [--start T] [--duration SECONDS] [--width 480] [--fps 10]` (15 s maximum) |
| One still image | `frame FILE --at 0:03 [--format jpg\|png]` |
| Another format | `convert FILE --to mp4\|mov\|webm\|mp3\|m4a\|wav` |

Add `--output PATH` to choose the file name. Without it, the result is saved next to the input.

## How to work

1. Use the path the user gave. If it is unclear which file they mean, ask.
2. Only ask for a setting when the request cannot be done without it, such as the start and end of a trim. Otherwise use the default and say which one you used.
3. For several steps (for example trim, then MP3), run them in order and feed each output into the next.
4. Report the output path and size from the JSON. For compression, say how much smaller it is; if it is not smaller, say so.

## Rules

- If the script says ffmpeg is missing, show the install instructions it printed and ask before installing anything.
- This skill does not fetch web links. If the user gives a link, use another installed skill that handles that service if there is one; otherwise ask them for the file.
- Never delete or replace the user's original file.
