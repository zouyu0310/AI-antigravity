#!/usr/bin/env python3
"""One-command Step-4 exporter: edge-tts voiceovers + 1080p 60fps MP4 + ffmpeg mix + ffprobe verify.

Automatically passes the full HTML duration (+0.15s) to export_mp4.py so the finale is NEVER truncated.

Usage:
    python3 export_voiced_mp4.py <episode.html> <episode_config.json> <final_output.mp4>
"""
import asyncio
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
EXPORT_SCRIPT = os.path.join(SCRIPT_DIR, "export_mp4.py")
VOICE_NAME = "zh-CN-XiaoxiaoNeural"


def ensure_dependencies(need_tts: bool = True):
    """Auto-install ffmpeg/ffprobe and edge-tts in fresh remote VMs if missing."""
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("[ENV] ffmpeg/ffprobe not found — installing via apt-get...", flush=True)
        subprocess.run(["sudo", "apt-get", "update", "-qq"], check=True)
        subprocess.run(["sudo", "apt-get", "install", "-y", "-qq", "ffmpeg"], check=True)
    if need_tts and importlib.util.find_spec("edge_tts") is None:
        print("[ENV] edge-tts not found — installing via pip...", flush=True)
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "edge-tts"], check=True)


async def gen_tts(text: str, out_mp3: str, rate: str = "+4%"):
    import edge_tts
    comm = edge_tts.Communicate(text, VOICE_NAME, rate=rate)
    await comm.save(out_mp3)


def main():
    if len(sys.argv) < 4:
        print("Usage: python3 export_voiced_mp4.py <episode.html> <episode_config.json> <final_output.mp4>")
        sys.exit(1)

    html_path = os.path.abspath(sys.argv[1])
    cfg_path = os.path.abspath(sys.argv[2])
    out_mp4 = os.path.abspath(sys.argv[3])

    with open(cfg_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    # Guard against awkward banned phrases in voiceovers
    voices = cfg.get("voices", [])
    for v in voices:
        for bad in ("点个大赞", "给你点赞", "血栓", "排毒", "第一关", "第二关", "第三关", "第1关", "第2关", "第3关", "第 1 关", "第 2 关", "第 3 关", "最后一关", "通关"):
            if bad in v["text"]:
                raise ValueError(f"Banned phrase '{bad}' found in voiceover: {v['text']}")

    ensure_dependencies(need_tts=bool(voices))

    # Compute exact full duration from config (matching build_episode.py)
    m = cfg["music"]
    beat_sec = 60.0 / float(m["bpm"])
    start_off = float(m.get("startOffset", 3.90))
    total_beats = int(m.get("totalBeats", 96))
    finale_start = float(m.get("finaleStart", round(start_off + total_beats * beat_sec + 0.04, 2)))
    duration = float(m.get("duration", round(finale_start + 4.35, 2)))
    export_dur = round(duration + 0.15, 2)

    with tempfile.TemporaryDirectory(prefix="dapangju_export_") as tmp:
        raw_mp4 = os.path.join(tmp, "raw_1080p.mp4")
        print(f"[1/3] Exporting 1080x1920 60fps base MP4 (duration={export_dur}s)...", flush=True)
        subprocess.run(
            ["python3", EXPORT_SCRIPT, html_path, raw_mp4, "60", str(export_dur)],
            check=True,
        )

        if not voices:
            os.replace(raw_mp4, out_mp4)
        else:
            print(f"[2/3] Generating {len(voices)} warm Chinese voiceovers ({VOICE_NAME})...", flush=True)
            v_files = []
            for idx, v in enumerate(voices):
                mp3 = os.path.join(tmp, f"v{idx}.mp3")
                asyncio.run(gen_tts(v["text"], mp3, v.get("rate", "+4%")))
                v_files.append((mp3, int(round(float(v["atSec"]) * 1000)), float(v.get("gain", 1.34))))

            print("[3/3] Mixing BGM + voiceovers with limiter...", flush=True)
            cmd = ["ffmpeg", "-y", "-i", raw_mp4]
            for mp3, _, _ in v_files:
                cmd += ["-i", mp3]
            fparts = ["[0:a]volume=0.88[bgm]"]
            labels = ["[bgm]"]
            for i, (_, ms, gain) in enumerate(v_files, start=1):
                fparts.append(f"[{i}:a]adelay={ms}|{ms},volume={gain:.2f}[v{i}]")
                labels.append(f"[v{i}]")
            fparts.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[aout]")
            cmd += [
                "-filter_complex", "; ".join(fparts),
                "-map", "0:v:0", "-map", "[aout]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
                "-movflags", "+faststart", out_mp4,
            ]
            subprocess.run(cmd, check=True)

    print("[VERIFY] ffprobe summary:")
    subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration,size",
            "-show_entries", "stream=codec_name,width,height,r_frame_rate,sample_rate",
            "-of", "default=noprint_wrappers=1", out_mp4,
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
