"""Keep the main take, replace its ending if needed and mix the bundled song by default."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys


DEFAULT_MUSIC = Path(__file__).resolve().parents[1] / "assets" / "default-bgm.wav"


def probe(path):
    raw = subprocess.check_output(["ffprobe", "-v", "error", "-of", "json",
                                   "-show_streams", "-show_format", str(path)])
    obj = json.loads(raw)
    streams = obj["streams"]
    video = next((x for x in streams if x["codec_type"] == "video"), None)
    audio = any(x["codec_type"] == "audio" for x in streams)
    duration = float((video or {}).get("duration") or obj["format"]["duration"])
    return video, audio, duration


def main():
    p = argparse.ArgumentParser()
    p.add_argument("main", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--ending", type=Path)
    p.add_argument("--cut", type=float, help="Start of silent replacement ending (seconds)")
    music = p.add_mutually_exclusive_group()
    music.add_argument("--music", type=Path, default=DEFAULT_MUSIC, help="替换内置配乐")
    music.add_argument("--no-music", action="store_true", help="只保留主片原声")
    p.add_argument("--gain", type=float, default=-6, help="配乐增益，默认 -6 dB")
    a = p.parse_args()
    if not all(shutil.which(x) for x in ("ffmpeg", "ffprobe")):
        p.error("请安装 FFmpeg 和 ffprobe。")
    if a.out.exists() or a.out.suffix.lower() != ".mp4":
        p.error("请选择新的 MP4 文件名。")
    if not -60 <= a.gain <= 6:
        p.error("音乐增益应在 -60 至 6 dB。")
    if a.no_music:
        a.music = None
    elif not a.music.is_file():
        p.error("找不到配乐，请检查安装包 assets 目录、用 --music 指定文件或用 --no-music 只保留原声。")
    video, audio, duration = probe(a.main)
    if not video:
        p.error("主片缺少视频。")
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-i", str(a.main)]
    graph = []
    base = duration
    fps = video["avg_frame_rate"]
    if a.ending:
        if a.cut is None or not 0.1 < a.cut <= duration:
            p.error("提供有效 --cut 秒数以替换片尾。")
        ev, _, length = probe(a.ending)
        if not ev:
            p.error("片尾缺少视频。")
        cmd.extend(["-i", str(a.ending)])
        base, duration = a.cut, a.cut + length
        w, h = video["width"], video["height"]
        graph += [f"[0:v]trim=end={base},setpts=PTS-STARTPTS,fps={fps},setsar=1,format=yuv420p[v0]",
                  f"[1:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},"
                  f"setpts=PTS-STARTPTS,fps={fps},setsar=1,format=yuv420p[v1]",
                  "[v0][v1]concat=n=2:v=1:a=0[v]"]
    elif a.cut is not None:
        p.error("--cut 需搭配 --ending。")
    if audio:
        graph += [f"[0:a]aresample=48000,aformat=channel_layouts=stereo,atrim=end={base},"
                  f"asetpts=PTS-STARTPTS,afade=t=out:st={base-.08}:d=0.08,apad,atrim=end={duration}[live]"]
    else:
        graph += [f"anullsrc=r=48000:cl=stereo,atrim=end={duration}[live]"]
    if a.music:
        _, has_music, seconds = probe(a.music)
        if not has_music:
            p.error("音乐文件没有音轨。")
        # Do not restart the song for a rounding difference of a few frames.
        if duration - seconds > 0.15:
            cmd.extend(["-stream_loop", "-1"])
        cmd.extend(["-i", str(a.music)])
        idx = 2 if a.ending else 1
        graph += [f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=end={duration},"
                  f"asetpts=PTS-STARTPTS,volume={a.gain}dB,afade=t=out:st={max(0,duration-.25)}:d=0.25[bg]",
                  "[live]asplit=2[dry][detector]",
                  "[detector]highpass=f=550,lowpass=f=3900[key]",
                  "[bg][key]sidechaincompress=threshold=0.075:ratio=3:attack=12:release=230[bed]",
                  "[dry][bed]amix=inputs=2:duration=first:normalize=0,"
                  "alimiter=limit=0.87:level=false:latency=true[mix]"]
    cmd.extend(["-filter_complex", ";".join(graph), "-map", "[v]" if a.ending else "0:v:0",
                "-map", "[mix]" if a.music else "[live]"])
    cmd.extend(["-c:v", "libx264", "-crf", "16"] if a.ending else ["-c:v", "copy"])
    cmd.extend(["-c:a", "aac", "-b:a", "192k", "-map_metadata", "-1",
                "-movflags", "+faststart", "-t", str(duration), str(a.out)])
    subprocess.run(cmd, check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(a.out),
                    "-f", "null", "-"], check=True)
    print("配乐", "仅原声" if not a.music else "内置" if a.music == DEFAULT_MUSIC else "自选")
    print("已解码验证", a.out.name, round(probe(a.out)[2], 2), "秒")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError):
        sys.exit("剪辑未完成，请检查文件与 FFmpeg。")
