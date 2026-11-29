---
name: edit-video
description: Edit or convert a video or audio file that is on the user's computer. Use when the user asks to trim or cut a clip, convert to MP3 or another format, compress or shrink a video, resize it to 9:16, 1:1 or 16:9, make a GIF, save a frame or thumbnail, or check a file's duration and resolution. Works on local files only, not web links.
---

# Edit video and audio files

Use `ffmpeg` on the user's computer. Each task below is one command. Replace `IN` with the input path
and `OUT` with the output path, both in double quotes. Keep the `file:` prefix in front of both: it
stops a name that starts with `-` or contains `:` from being misread.

## Before every command

1. **Check ffmpeg.** Run `ffmpeg -version`. If it is missing, tell the user how to install it
   (macOS: `brew install ffmpeg`; Windows: `winget install ffmpeg`; Linux: `sudo apt install ffmpeg`)
   and ask before installing anything.
2. **Check the input.** It must be an existing file on this computer. If it is unclear which file the
   user means, ask.
3. **Read its details** with `ffprobe -v error -show_entries format=duration:stream=codec_type,codec_name,width,height -of json "file:IN"`.
   If `ffprobe` is missing, use `ffmpeg -hide_banner -i "file:IN"` and read the `Duration:` and
   `Stream` lines (it exits with an error; that is expected).
   - A start time at or past the duration would give an empty file: refuse and say how long the file is.
   - With no video stream (an audio file), refuse compress, resize, GIF, frame, and conversion to
     MP4, MOV or WebM, because there is no picture.
4. **Choose OUT.** Unless the user named one, save next to the input as `NAME-SUFFIX.EXT` (suffixes
   below). If that file exists, add `-2`, `-3` and so on. Never reuse the input's path.

Every command starts with `ffmpeg -hide_banner -loglevel error -n`. The `-n` means ffmpeg refuses to
overwrite a file, so never replace it with `-y`.

## Commands

Times are seconds (`12.5`) or `H:MM:SS`. `-ss START` before `-i` sets the start; `-t LENGTH` is the
length (end minus start).

| The user wants | After `ffmpeg -hide_banner -loglevel error -n` | Suffix, extension |
| --- | --- | --- |
| Cut a video clip | `-ss START -t LENGTH -i "file:IN" -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2" -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -movflags +faststart -c:a aac -b:a 160k "file:OUT"` | `trimmed`, input's mp4/mov, else mp4 |
| Cut an audio file | `-ss START -t LENGTH -i "file:IN"` plus the audio options for its format from "Another format" | `trimmed`, input's own (mp3, m4a, wav), else m4a |
| Audio as MP3 | `[-ss START -t LENGTH] -i "file:IN" -vn -c:a libmp3lame -q:a 2 "file:OUT"` (`-q:a 5` standard, `0` best) | `audio`, mp3 |
| Smaller file | `-i "file:IN" -vf "scale='if(gte(iw,ih),trunc(min(L,iw)/2)*2,-2)':'if(gte(iw,ih),-2,trunc(min(L,ih)/2)*2)'" -c:v libx264 -preset medium -crf C -pix_fmt yuv420p -movflags +faststart -c:a aac -b:a 96k "file:OUT"` | `compressed`, mp4 |
| Change shape, fit with bars | `-i "file:IN" -vf "scale=W:H:force_original_aspect_ratio=decrease,pad=W:H:(ow-iw)/2:(oh-ih)/2,setsar=1" -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -movflags +faststart -c:a aac -b:a 160k "file:OUT"` | `9x16`, `1x1` or `16x9`, mp4 |
| Change shape, crop to fill | as above with `-vf "scale=W:H:force_original_aspect_ratio=increase,crop=W:H,setsar=1"` | same |
| Animated GIF | `[-ss START] -t SECONDS -i "file:IN" -vf "fps=10,scale='min(480,iw)':-2:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse" -loop 0 "file:OUT"` | `animated`, gif |
| One still image | `[-ss TIME] -i "file:IN" -frames:v 1 -update 1 [-q:v 2 for jpg] "file:OUT"` | `frame`, jpg (or png) |
| Another format | `-i "file:IN"` then: mp4/mov `-vf "scale=trunc(iw/2)*2:trunc(ih/2)*2" -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -movflags +faststart -c:a aac -b:a 160k`; webm `-c:v libvpx-vp9 -crf 32 -b:v 0 -c:a libopus`; mp3 `-vn -c:a libmp3lame -q:a 2`; m4a `-vn -c:a aac -b:a 160k`; wav `-vn -c:a pcm_s16le`; then `"file:OUT"` | `converted`, chosen format |

Settings:
- **Compression levels** (`C`, `L`): light `23`, `1920`; medium (default) `28`, `1280`; strong `32`, `854`. Never enlarges.
- **Shapes** (`W`, `H`): 9:16 `1080`, `1920`; 1:1 `1080`, `1080`; 16:9 `1920`, `1080`. Default to bars.
- **GIF:** 15 seconds at most, default 5. Width 16–1080 (default 480), 1–30 frames per second (default 10).
- **Frame:** default time 0, default format jpg.

## How to work

1. Only ask for a setting when the request can't be done without it, such as the start and end of
   a trim. Otherwise use the default and say which one you used.
2. For several steps (for example trim, then MP3), run them in order and use each output as the next input.
3. After each command, check OUT exists and is not empty. If ffmpeg failed or OUT is empty, delete
   only that OUT (never any other file) and explain the error in plain words. "does not contain any
   stream" means the file has no audio or video track that this task can use.
4. Report the output path and size. For compression, say how much smaller it is; if it is not
   smaller, say so.

## Rules

- Never delete, overwrite or change the user's original file.
- Only run `ffmpeg` and `ffprobe` with the options above on files the user named.
- This skill does not fetch web links. If the user gives a link, use another installed skill that
  handles that service if there is one; otherwise ask them for the file.
