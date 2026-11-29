# TikTokio Video Tools

Edit video and audio files on your own computer by asking Claude. Trim clips, make MP3s, compress,
resize for vertical, square or widescreen, create GIFs, save still frames and convert formats.

## Requirements

Python 3.9 or newer and [ffmpeg](https://ffmpeg.org) (macOS: `brew install ffmpeg`, Windows:
`winget install ffmpeg`, Linux: `sudo apt install ffmpeg`).

## Examples

- "Cut ~/Movies/demo.mp4 from 0:05 to 0:20."
- "Turn interview.mov into an MP3."
- "Make this video small enough to email."
- "Make a vertical 9:16 version of promo.mp4, then a 4-second GIF from it."

## What it runs

Claude runs the included Python script (`skills/edit-video/scripts/video.py`), which runs `ffmpeg`
and, if present, `ffprobe` on the file you name and writes the result as a new file.

## Your data

Files are processed locally with ffmpeg. The plugin makes no network requests and collects nothing.
Original files are never changed or overwritten.

## License

MIT, see [LICENSE](LICENSE).

## Problems

"ffmpeg is not installed": install it, or set the `FFMPEG` environment variable to its path.
Support: contact@tiktokio.si
