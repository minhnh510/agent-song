#!/usr/bin/env python3
"""Nối một đoạn master vào video hướng dẫn bằng FFmpeg."""
import argparse
import json
import math
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


def inspect(path):
    raw = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,width,height,avg_frame_rate:format=duration",
         "-of", "json", str(path)]
    )
    return json.loads(raw)


def duration(media):
    length = float(media["format"]["duration"])
    if not math.isfinite(length) or length <= 0:
        raise ValueError("Tệp phải có thời lượng hữu hạn và lớn hơn 0.")
    return length


def build(args):
    tutorial = inspect(args.video)
    video = next((s for s in tutorial["streams"] if s["codec_type"] == "video"), None)
    if not video or not any(s["codec_type"] == "audio" for s in tutorial["streams"]):
        raise ValueError("Video hướng dẫn cần có cả hình và tiếng.")
    master = inspect(args.master)
    if not any(s["codec_type"] == "audio" for s in master["streams"]):
        raise ValueError("Tệp master cần có ít nhất một luồng âm thanh.")
    cut = duration(tutorial) - args.trim_end
    if cut <= 0:
        raise ValueError("Khoảng cắt cuối phải ngắn hơn video.")
    if args.start + args.duration > duration(master) + 0.001:
        raise ValueError("Đoạn nghe vượt quá thời lượng bản master.")
    if args.visual:
        visual = inspect(args.visual)
        if not any(s["codec_type"] == "video" for s in visual["streams"]):
            raise ValueError("Hình minh họa cần có luồng video.")
        if duration(visual) + 0.001 < args.duration:
            raise ValueError("Video minh họa ngắn hơn đoạn nghe.")
    width = video["width"] - video["width"] % 2
    height = video["height"] - video["height"] % 2
    fps = video["avg_frame_rate"]
    if fps == "0/0":
        fps = "30"
    screen = (
        f"fps={fps},scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p"
    )
    stereo = "aresample=48000,aformat=channel_layouts=stereo"
    fade_in = min(0.10, args.duration / 4)
    fade_out = min(1.25, args.duration / 3)
    length = args.duration
    filters = (
        f"[0:v:0]trim=duration={cut:.9f},setpts=PTS-STARTPTS,{screen}[v0];"
        f"[0:a:0]{stereo},apad,atrim=duration={cut:.9f},asetpts=PTS-STARTPTS[a0];"
        f"[1:v:0]trim=duration={length:.9f},setpts=PTS-STARTPTS,{screen}[v1];"
        f"[2:a:0]atrim=duration={length:.9f},asetpts=PTS-STARTPTS,{stereo},"
        f"volume={args.gain_db}dB,afade=t=in:d={fade_in:.6f},"
        f"afade=t=out:st={length-fade_out:.6f}:d={fade_out:.6f}[a1];"
        "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]"
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-xerror"]
    with TemporaryDirectory(dir=args.output.parent) as temp:
        temp = Path(temp)
        if args.visual:
            visual_input = ["-i", str(args.visual)]
        else:
            still = temp / "last-frame.png"
            subprocess.run(
                [*ffmpeg, "-ss", str(max(0, cut - .4)), "-i", str(args.video),
                 "-frames:v", "1", str(still)], check=True,
            )
            visual_input = ["-loop", "1", "-framerate", fps, "-i", str(still)]
        result = temp / "result.mp4"
        subprocess.run(
            [*ffmpeg, "-i", str(args.video), *visual_input,
             "-ss", str(args.start), "-i", str(args.master),
             "-filter_complex", filters, "-map", "[v]", "-map", "[a]",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
             "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(result)],
            check=True,
        )
        result.rename(args.output)
    print(args.output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("video", "master", "output"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    parser.add_argument("--visual", type=Path, help="Video minh họa riêng cho đoạn nghe.")
    parser.add_argument("--start", required=True, type=float, help="Mốc đầu trên master, tính bằng giây.")
    parser.add_argument("--duration", required=True, type=float, help="Thời lượng đoạn nghe, tính bằng giây.")
    parser.add_argument("--trim-end", default=0.0, type=float, help="Giây cắt ở đuôi video trước khi nối.")
    parser.add_argument("--gain-db", default=-1.0, type=float, help="Gain áp riêng lên đoạn nghe, đơn vị dB.")
    args = parser.parse_args()
    values = (args.start, args.duration, args.trim_end, args.gain_db)
    if not all(map(math.isfinite, values)) or args.start < 0 or args.duration <= 0 or args.trim_end < 0:
        parser.error("Mốc thời gian và thời lượng không hợp lệ.")
    if args.output.suffix.lower() != ".mp4" or args.output.exists():
        parser.error("Chọn đường dẫn MP4 mới để tránh ghi đè.")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        parser.error("Cần FFmpeg và ffprobe trong PATH.")
    try:
        build(args)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Lỗi nối video: {error}\n")


if __name__ == "__main__":
    main()
