#!/usr/bin/env python3
"""Local video and audio editing with ffmpeg. Prints one JSON object. Never overwrites files."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

MAX_GIF_SECONDS = 15
INSTALL_HELP = (
    "ffmpeg is not installed. Install it, then try again: "
    "macOS: `brew install ffmpeg` (needs Homebrew); Windows: `winget install ffmpeg`; "
    "Linux: `sudo apt install ffmpeg`. Or set the FFMPEG environment variable to its path."
)


class ToolError(Exception):
    pass


def find_ffmpeg():
    path = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if not path:
        raise ToolError(INSTALL_HELP)
    return path


def seconds(text):
    """'75', '75.5', '1:15' or '1:02:05' -> seconds."""
    parts = str(text).strip().split(":")
    if len(parts) > 3:
        raise argparse.ArgumentTypeError("use a time like 12.5, 1:15 or 1:02:05")
    try:
        values = [float(p) for p in parts]
    except ValueError:
        raise argparse.ArgumentTypeError("use a time like 12.5, 1:15 or 1:02:05")
    if any(v < 0 or v != v or v == float("inf") for v in values) or any(v >= 60 for v in values[1:]):
        raise argparse.ArgumentTypeError("use a time like 12.5, 1:15 or 1:02:05")
    total = 0.0
    for v in values:
        total = total * 60 + v
    return total


def input_path(path):
    full = os.path.abspath(os.path.expanduser(path))
    if not os.path.isfile(full):
        raise ToolError("No such file on this computer: %s" % path)
    return full


def output_path(source, requested, suffix, extension):
    """A path that does not exist yet. An explicit --output that exists is refused."""
    if requested:
        full = os.path.abspath(os.path.expanduser(requested))
        if os.path.exists(full):
            raise ToolError("Output already exists, choose another name: %s" % full)
        if not os.path.isdir(os.path.dirname(full)):
            raise ToolError("Output folder does not exist: %s" % os.path.dirname(full))
        return full
    stem = os.path.splitext(source)[0]
    candidate = "%s-%s.%s" % (stem, suffix, extension)
    n = 2
    while os.path.exists(candidate):
        candidate = "%s-%s-%d.%s" % (stem, suffix, n, extension)
        n += 1
    return candidate


def time_range(start, end):
    if start is not None and end is not None and end <= start:
        raise ToolError("The end time must be after the start time.")
    args = []
    if start:
        args += ["-ss", "%.3f" % start]
    if end is not None:
        args += ["-t", "%.3f" % (end - (start or 0))]
    return args


H264 = ["-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
# H.264 with yuv420p needs even width and height.
EVEN = ["-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2"]
AUDIO_EXTENSIONS = ("mp3", "m4a", "wav", "aac", "flac", "ogg", "opus")
NEEDS_VIDEO = ("compress", "resize", "gif", "frame")
AAC = ["-c:a", "aac", "-b:a", "160k"]
MP3_QUALITY = {"standard": "5", "high": "2", "best": "0"}
COMPRESS = {"light": ("23", 1920), "medium": ("28", 1280), "strong": ("32", 854)}
RATIOS = {"9:16": (1080, 1920), "1:1": (1080, 1080), "16:9": (1920, 1080)}
CONVERT = {
    "mp4": EVEN + H264 + ["-crf", "20"] + AAC,
    "mov": EVEN + H264 + ["-crf", "20"] + AAC,
    "webm": ["-c:v", "libvpx-vp9", "-crf", "32", "-b:v", "0", "-c:a", "libopus"],
    "mp3": ["-vn", "-c:a", "libmp3lame", "-q:a", "2"],
    "m4a": ["-vn"] + AAC,
    "wav": ["-vn", "-c:a", "pcm_s16le"],
}


def plan(args):
    """Return (source, destination, seek args before -i, args after -i)."""
    src = input_path(args.input)
    ext = os.path.splitext(src)[1].lstrip(".").lower()
    cmd = args.command
    audio_only = ext in AUDIO_EXTENSIONS
    if audio_only and (cmd in NEEDS_VIDEO or (cmd == "convert" and args.to in ("mp4", "mov", "webm"))):
        raise ToolError("This is an audio file, so there is no picture for '%s'." % cmd)

    if cmd == "trim" and audio_only:
        keep = ext if ext in CONVERT else "m4a"
        dst = output_path(src, args.output, "trimmed", keep)
        return src, dst, time_range(args.start, args.end), CONVERT[keep]
    if cmd == "trim":
        keep = ext if ext in ("mp4", "mov") else "mp4"
        dst = output_path(src, args.output, "trimmed", keep)
        return src, dst, time_range(args.start, args.end), EVEN + H264 + ["-crf", "18"] + AAC
    if cmd == "mp3":
        dst = output_path(src, args.output, "audio", "mp3")
        return src, dst, time_range(args.start, args.end), ["-vn", "-c:a", "libmp3lame", "-q:a", MP3_QUALITY[args.quality]]
    if cmd == "compress":
        crf, longest = COMPRESS[args.level]
        # Limit the longest side without enlarging; both sides come out even.
        scale = (
            "scale='if(gte(iw,ih),trunc(min(%d,iw)/2)*2,-2)':'if(gte(iw,ih),-2,trunc(min(%d,ih)/2)*2)'"
            % (longest, longest)
        )
        dst = output_path(src, args.output, "compressed", "mp4")
        return src, dst, [], ["-vf", scale] + H264 + ["-crf", crf, "-c:a", "aac", "-b:a", "96k"]
    if cmd == "resize":
        w, h = RATIOS[args.ratio]
        if args.mode == "crop":
            vf = "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,setsar=1" % (w, h, w, h)
        else:
            vf = "scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2,setsar=1" % (w, h, w, h)
        dst = output_path(src, args.output, args.ratio.replace(":", "x"), "mp4")
        return src, dst, [], ["-vf", vf] + H264 + ["-crf", "20"] + AAC
    if cmd == "gif":
        if not 0 < args.duration <= MAX_GIF_SECONDS:
            raise ToolError("A GIF can be up to %d seconds long." % MAX_GIF_SECONDS)
        if not 16 <= args.width <= 1080 or not 1 <= args.fps <= 30:
            raise ToolError("Use a width of 16-1080 and 1-30 frames per second.")
        vf = (
            "fps=%d,scale='min(%d,iw)':-2:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse"
            % (args.fps, args.width)
        )
        dst = output_path(src, args.output, "animated", "gif")
        pre = (["-ss", "%.3f" % args.start] if args.start else []) + ["-t", "%.3f" % args.duration]
        return src, dst, pre, ["-vf", vf, "-loop", "0"]
    if cmd == "frame":
        dst = output_path(src, args.output, "frame", args.format)
        pre = ["-ss", "%.3f" % args.at] if args.at else []
        return src, dst, pre, ["-frames:v", "1", "-update", "1"] + (["-q:v", "2"] if args.format == "jpg" else [])
    if cmd == "convert":
        dst = output_path(src, args.output, "converted", args.to)
        return src, dst, [], CONVERT[args.to]
    raise ToolError("Unknown command")


def describe(ffmpeg, src):
    """Duration and streams read from `ffmpeg -i`, for installs without ffprobe."""
    done = subprocess.run([ffmpeg, "-hide_banner", "-i", "file:" + src], capture_output=True, text=True, errors="replace")
    text = done.stderr
    if "Input #0" not in text:
        raise ToolError("Could not read this file: %s" % text.strip()[-300:])
    length = re.search(r"Duration: (\d+):(\d\d):(\d\d(?:\.\d+)?)", text)
    duration = int(length.group(1)) * 3600 + int(length.group(2)) * 60 + float(length.group(3)) if length else 0.0
    streams = []
    for kind, codec, rest in re.findall(r"Stream #\d+:\d+.*?: (Video|Audio): (\w+)(.*)", text):
        stream = {"codec_type": kind.lower(), "codec_name": codec}
        size = re.search(r", (\d{2,5})x(\d{2,5})(?=[ ,]|$)", rest)
        if kind == "Video" and size:
            stream["width"], stream["height"] = int(size.group(1)), int(size.group(2))
        streams.append(stream)
    return duration, streams


def info(path):
    src = input_path(path)
    result = {"ok": True, "file": src, "bytes": os.path.getsize(src)}
    probe = os.environ.get("FFPROBE") or shutil.which("ffprobe")
    if not probe:
        result["duration_seconds"], result["streams"] = describe(find_ffmpeg(), src)
        return result
    done = subprocess.run(
        [probe, "-v", "error", "-of", "json", "-show_format", "-show_streams", "file:" + src],
        capture_output=True, text=True,
    )
    if done.returncode != 0:
        raise ToolError("Could not read this file: %s" % done.stderr.strip()[-300:])
    data = json.loads(done.stdout or "{}")
    result["duration_seconds"] = float(data.get("format", {}).get("duration", 0) or 0)
    result["streams"] = [
        {k: s[k] for k in ("codec_type", "codec_name", "width", "height") if k in s}
        for s in data.get("streams", [])
    ]
    return result


def check_start(ffmpeg, args):
    """ffmpeg 'succeeds' with an empty file when the start is past the end, so check first."""
    start = getattr(args, "start", None) or getattr(args, "at", None)
    if not start:
        return
    duration = describe(ffmpeg, input_path(args.input))[0]
    if duration and start >= duration:
        raise ToolError("That start time is past the end: the file is %.1f seconds long." % duration)


def explain(command, stderr):
    """A plain message for the failures users actually hit; otherwise ffmpeg's own words."""
    if "does not contain any stream" in stderr:
        track = "audio" if command == "mp3" else "audio or video"
        return "This file has no %s track that '%s' can use." % (track, command)
    if command == "frame" and not stderr:
        return "There is no frame at that time. The video may be shorter than that."
    return "ffmpeg could not do this: %s" % (stderr[-500:] or "no output was produced")


def run(args):
    if args.command == "info":
        return info(args.input)
    ffmpeg = find_ffmpeg()
    src, dst, before, after = plan(args)
    check_start(ffmpeg, args)
    command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-n"] + before + ["-i", "file:" + src] + after + ["file:" + dst]
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode != 0 or not os.path.isfile(dst) or os.path.getsize(dst) == 0:
        if os.path.isfile(dst):
            os.remove(dst)  # only ever the file this run created
        raise ToolError(explain(args.command, done.stderr.strip()))
    return {"ok": True, "output": dst, "bytes": os.path.getsize(dst), "input_bytes": os.path.getsize(src)}


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)

    def add(name):
        s = sub.add_parser(name)
        s.add_argument("input")
        if name != "info":
            s.add_argument("--output")
        return s

    add("info")
    s = add("trim")
    s.add_argument("--start", type=seconds, default=0.0)
    s.add_argument("--end", type=seconds, required=True)
    s = add("mp3")
    s.add_argument("--quality", choices=MP3_QUALITY, default="high")
    s.add_argument("--start", type=seconds)
    s.add_argument("--end", type=seconds)
    add("compress").add_argument("--level", choices=COMPRESS, default="medium")
    s = add("resize")
    s.add_argument("--ratio", choices=RATIOS, required=True)
    s.add_argument("--mode", choices=("pad", "crop"), default="pad")
    s = add("gif")
    s.add_argument("--start", type=seconds, default=0.0)
    s.add_argument("--duration", type=float, default=5.0)
    s.add_argument("--width", type=int, default=480)
    s.add_argument("--fps", type=int, default=10)
    s = add("frame")
    s.add_argument("--at", type=seconds, default=0.0)
    s.add_argument("--format", choices=("jpg", "png"), default="jpg")
    add("convert").add_argument("--to", choices=CONVERT, required=True)
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        print(json.dumps(run(args)))
        return 0
    except ToolError as error:
        print(json.dumps({"ok": False, "error": str(error)}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
