# TikTokio Video Tools

Edit video and audio files on your own computer by asking Claude. Trim clips, make MP3s, compress,
resize for vertical, square or widescreen, create GIFs, save still frames and convert formats.

## Requirements

[ffmpeg](https://ffmpeg.org) (macOS: `brew install ffmpeg`, Windows:
`winget install ffmpeg`, Linux: `sudo apt install ffmpeg`).

## Examples

- "Cut ~/Movies/demo.mp4 from 0:05 to 0:20."
- "Turn interview.mov into an MP3."
- "Make this video small enough to email."
- "Make a vertical 9:16 version of promo.mp4, then a 4-second GIF from it."

## What it runs

The plugin is a single skill: written instructions, with no scripts or programs of its own. When you
ask for an edit, Claude runs `ffmpeg` (and `ffprobe` to read a file's length and size) on the file you
name, using the commands in `skills/edit-video/SKILL.md`. Every command uses ffmpeg's `-n` option, so
an existing file is never overwritten, and the result is saved as a new file.

## Your data

Files are processed locally with ffmpeg. The plugin makes no network requests and collects nothing.
Original files are never changed or overwritten.

## License

MIT, see [LICENSE](LICENSE).

## Problems

"ffmpeg is not installed": install it as shown above, then ask again.
Support: contact@tiktokio.si
