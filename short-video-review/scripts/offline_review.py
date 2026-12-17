#!/usr/bin/env python3
"""对本地短视频抽帧并截取试听片段。需要 ffmpeg 和 ffprobe。"""
import argparse
import json
import math
import subprocess
import wave
from fractions import Fraction
from pathlib import Path


def run(*args):
    return subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True,
                          check=True, timeout=90).stdout


def number(value, default=0):
    try:
        return float(Fraction(str(value).replace(":", "/")))
    except (ValueError, ZeroDivisionError):
        return default


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="新建的输出目录，不能已存在")
    sampling = parser.add_mutually_exclusive_group()
    sampling.add_argument("--at", type=float, nargs="+", default=[], help="额外采样时间，单位为秒")
    sampling.add_argument("--opening-only", action="store_true", help="仅看前五秒，避免后文影响首刷印象")
    args = parser.parse_args()
    if not args.video.is_file():
        parser.error("请输入本地视频文件路径")
    if not all(math.isfinite(t) and t >= 0 for t in args.at):
        parser.error("时间必须是非负有限数")
    source = str(args.video.resolve())
    opts = ["-v", "error", "-protocol_whitelist", "file"]
    probe = json.loads(run("ffprobe", *opts, "-show_streams", "-show_format",
                           "-of", "json", source))
    streams = probe["streams"]
    video = next((s for s in streams if s.get("codec_type") == "video"
                  and not s.get("disposition", {}).get("attached_pic")), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not video:
        parser.error("未找到视频轨道")
    duration = number(video.get("duration")) or number(probe["format"].get("duration"))
    if duration <= 0:
        parser.error("无法确定视频时长，请提供可定位的本地成片")
    w, h = video["width"], video["height"]
    w = round(w * (number(video.get("sample_aspect_ratio")) or 1))
    angle = next((d["rotation"] for d in video.get("side_data_list", []) if "rotation" in d),
                 video.get("tags", {}).get("rotate", 0))
    if round(float(angle) / 90) % 2:
        w, h = h, w
    args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
    scale = min(1, 720 / max(w, h))
    thumbnail = f"scale={max(2,round(w*scale))}:{max(2,round(h*scale))},setsar=1"
    frames, clips, missing = [], [], []
    limit = min(duration, 5.0) if args.opening_only else duration
    info = dict(duration_s=duration, sample_until_s=limit, display_width=w, display_height=h,
                has_audio=audio is not None, frames=frames, audio=clips, missing=missing,
                note="时间为视频轴上的近似采样位置，声音为 24 kHz 单声道试听。")
    targets = {t for t in args.at if t < duration}
    if len(targets) < len(set(args.at)):
        missing.append("已跳过片尾及以外的指定时间点")
    fps = number(video.get("avg_frame_rate")) or 25
    last = max(0, limit - max(1.2 / fps, 0.05))

    def extract(t, path, *options):
        try:
            bounds = ["-t", str(limit-t)] if args.opening_only else []
            run("ffmpeg", "-n", *opts, "-ss", str(t), *bounds, "-i", source, *options, str(path))
            if path.is_file() and path.stat().st_size > 80:
                return True
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            pass
        missing.append(f"{path.name} 未成功采样")
        if path.is_file():
            path.unlink()
        return False

    times = {0, .5, 1, 2, 3, 5, limit * .25, limit * .5, limit * .75, last}
    if args.opening_only:
        times.update({1.5, 4, 4.5})
    for t in sorted({round(min(t, last), 4) for t in times | targets if t < limit}):
        path = args.out / f"frame_{t:010.4f}.jpg"
        if extract(t, path, "-map", f"0:{video['index']}", "-frames:v", "1",
                   "-vf", thumbnail, "-q:v", "3"):
            frames.append(dict(seek_s=t, file=path.name))

    if audio is None:
        missing.append("原片无音轨")
    else:
        windows = [(0, min(limit, 10))]
        for t in sorted(targets | {limit / 2, limit}):
            start, end = max(windows[-1][1], t - 3), min(limit, t + 3)
            if end > start:
                windows.append((start, end))
        for start, end in windows:
            path = args.out / f"audio_{len(clips):02}_{start:010.4f}.wav"
            if extract(start, path, "-map", f"0:{audio['index']}", "-t", str(end-start),
                       "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le"):
                with wave.open(str(path), "rb") as wav:
                    length = wav.getnframes() / wav.getframerate()
                clips.append(dict(seek_s=round(start, 4), duration_s=round(length, 4), file=path.name))
    report = args.out / "manifest.json"
    report.write_text(json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(report)
    if not frames:
        raise SystemExit("没有成功抽取画面，请检查视频或 ffmpeg")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(str(exc)) from None
