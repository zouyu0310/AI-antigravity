#!/usr/bin/env python3
"""Low-token 4-in-1 visual & audio smoke-tester for @运动员大胖橘 HTML episodes.

Captures 4 key frames (hook, double-hit, single-hit, finale) via Playwright, checks for
zero JS errors and valid offline WAV synthesis, and stitches all 4 frames into ONE 2x2
JPEG contact sheet so visual inspection costs 75% fewer image tokens!

Usage:
    python3 inspect_html.py <input.html> <contact_sheet.jpg> [t_both] [t_single] [t_finale]
"""
import base64
import io
import os
import sys
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 inspect_html.py <input.html> <contact_sheet.jpg> [t_both] [t_single] [t_finale]")
        sys.exit(1)

    html_url = "file://" + os.path.abspath(sys.argv[1])
    out_jpg = os.path.abspath(sys.argv[2])

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 720, "height": 1280})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(html_url, wait_until="networkidle")
        page.wait_for_timeout(350)

        dur = float(page.evaluate("window.__EXPORT_API__.duration"))
        t_hook = 1.20
        t_both = float(sys.argv[3]) if len(sys.argv) > 3 else 4.00
        t_single = float(sys.argv[4]) if len(sys.argv) > 4 else 17.02
        t_finale = float(sys.argv[5]) if len(sys.argv) > 5 else max(0.0, dur - 2.0)

        # Verify offline WAV synthesis works cleanly
        wav_len = page.evaluate("window.__EXPORT_API__.renderOfflineWavBase64().then(s => s.length)")
        page.evaluate("window.__EXPORT_API__.prepareHiRes(1.0)")

        shots = [("HOOK", t_hook), ("BOTH_HIT", t_both), ("SINGLE_HIT", t_single), ("FINALE", t_finale)]
        tiles = []
        tw, th = 450, 800
        for label, ts in shots:
            page.evaluate(f"window.__EXPORT_API__.renderAt({ts})")
            data_url = page.evaluate("document.getElementById('videoCanvas').toDataURL('image/png')")
            im = Image.open(io.BytesIO(base64.b64decode(data_url.split(",", 1)[1]))).convert("RGB")
            im = im.resize((tw, th), Image.Resampling.LANCZOS)
            d = ImageDraw.Draw(im)
            d.rectangle((8, 8, 175, 36), fill=(25, 25, 25))
            d.text((16, 15), f"{label} @ {ts:.2f}s", fill=(255, 235, 150))
            tiles.append(im)
        browser.close()

    pad = 12
    sheet = Image.new("RGB", (tw * 2 + pad * 3, th * 2 + pad * 3), (36, 36, 38))
    positions = [
        (pad, pad),
        (tw + pad * 2, pad),
        (pad, th + pad * 2),
        (tw + pad * 2, th + pad * 2),
    ]
    for im, pos in zip(tiles, positions):
        sheet.paste(im, pos)

    os.makedirs(os.path.dirname(out_jpg), exist_ok=True)
    sheet.save(out_jpg, "JPEG", quality=86, optimize=True)
    print(f"OK: Saved 2x2 contact sheet -> {out_jpg} ({os.path.getsize(out_jpg)/1024:.1f} KB)")
    print(f"DURATION={dur:.2f}s | WAV_B64_LEN={wav_len} | JS_ERRORS={errors if errors else 'NONE'}")
    if errors:
        sys.exit(2)


if __name__ == "__main__":
    main()
