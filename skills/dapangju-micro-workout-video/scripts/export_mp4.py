#!/usr/bin/env python3
"""Offline 1080x1920 60fps H.264+AAC MP4 exporter for 大胖橘 rhythm workout HTML templates.

Usage:
    python3 export_mp4.py <input_html> <output_mp4> [fps=60] [duration_sec=56]
"""
import base64
import os
import subprocess
import sys
import tempfile
import time
from playwright.sync_api import sync_playwright

if len(sys.argv) < 3:
    print("Usage: python3 export_mp4.py <input_html> <output_mp4> [fps=60] [duration_sec=56]")
    sys.exit(1)

HTML_PATH = "file://" + os.path.abspath(sys.argv[1])
OUT_MP4 = os.path.abspath(sys.argv[2])
FPS = int(sys.argv[3]) if len(sys.argv) > 3 else 60
DURATION = float(sys.argv[4]) if len(sys.argv) > 4 else 56.0
TOTAL_FRAMES = int(round(FPS * DURATION))

t_start = time.time()
wav_fd, wav_path = tempfile.mkstemp(suffix=".wav")
os.close(wav_fd)

try:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1200, "height": 2000})
        page.goto(HTML_PATH, wait_until="load")
        page.wait_for_timeout(300)

        print("Rendering offline stereo WAV...", flush=True)
        wav_b64 = page.evaluate("() => window.__EXPORT_API__.renderOfflineWavBase64()")
        with open(wav_path, "wb") as f:
            f.write(base64.b64decode(wav_b64))
        print(f"Audio WAV saved in {time.time()-t_start:.1f}s", flush=True)

        page.evaluate("() => window.__EXPORT_API__.prepareHiRes(1.5)")

        ffmpeg_cmd = [
            "ffmpeg", "-y", "-loglevel", "warning",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(FPS), "-i", "-",
            "-i", wav_path,
            "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest",
            OUT_MP4,
        ]
        stderr_file = tempfile.TemporaryFile(mode="w+b")
        proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=stderr_file)

        batch_size = 15
        for start_i in range(0, TOTAL_FRAMES, batch_size):
            end_i = min(TOTAL_FRAMES, start_i + batch_size)
            b64_list = page.evaluate("""([s, e, fps]) => {
                const c = document.getElementById('videoCanvas');
                const out = [];
                for (let i = s; i < e; i++) {
                    window.__EXPORT_API__.renderAt(i / fps);
                    out.push(c.toDataURL('image/jpeg', 0.95).slice(23));
                }
                return out;
            }""", [start_i, end_i, FPS])
            for b64 in b64_list:
                proc.stdin.write(base64.b64decode(b64))
            if start_i % 600 == 0 or end_i == TOTAL_FRAMES:
                print(f"Frames {end_i}/{TOTAL_FRAMES} ({end_i*100/TOTAL_FRAMES:.0f}%) - {time.time()-t_start:.1f}s", flush=True)

        proc.stdin.close()
        ret = proc.wait()
        stderr_file.seek(0)
        stderr_out = stderr_file.read().decode("utf-8", errors="ignore")
        stderr_file.close()
        browser.close()
        if ret != 0:
            print("FFMPEG ERROR:", stderr_out[-1500:])
            sys.exit(ret)
finally:
    if os.path.exists(wav_path):
        os.remove(wav_path)

print(f"DONE: {OUT_MP4} ({os.path.getsize(OUT_MP4)/1024/1024:.2f} MB) in {time.time()-t_start:.1f}s")
