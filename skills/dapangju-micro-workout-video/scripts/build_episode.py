#!/usr/bin/env python3
"""Modular low-token 9:16 HTML generator for @运动员大胖橘 micro-workout episodes.

Instead of rewriting ~1,200 lines of Canvas/HUD/WebAudio/Base64 boilerplate per episode,
pass a compact ~60-line JSON config and generate a complete, beat-locked, standalone HTML.

Usage:
    python3 build_episode.py <episode_config.json> <output.html>
"""
import base64
import json
import os
import sys

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES_DIR = os.path.join(SKILL_DIR, "resources")


def load_image_data_uri(path_or_name: str, cfg_dir: str) -> str:
    if not path_or_name:
        return ""
    if path_or_name.startswith("data:image/"):
        return path_or_name
    candidates = [
        path_or_name,
        os.path.join(cfg_dir, path_or_name),
        os.path.join(RES_DIR, path_or_name),
    ]
    found = next((p for p in candidates if os.path.isfile(p)), None)
    if not found:
        raise FileNotFoundError(f"Sprite not found: {path_or_name} (checked {candidates})")
    ext = os.path.splitext(found)[1].lower().lstrip(".")
    mime = "image/webp" if ext == "webp" else ("image/png" if ext == "png" else "image/jpeg")
    with open(found, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def audit_config(cfg: dict) -> dict:
    """Validate musical beat alignment, forbidden phrases, and duration math."""
    bpm = float(cfg["music"]["bpm"])
    beat_sec = 60.0 / bpm
    beats_per_bar = int(cfg["music"].get("beatsPerBar", 4))
    start_offset = float(cfg["music"].get("startOffset", 3.90))
    total_beats = int(cfg["music"].get("totalBeats", 96))
    finale_start = float(cfg["music"].get("finaleStart", round(start_offset + total_beats * beat_sec + 0.04, 2)))
    duration = float(cfg["music"].get("duration", round(finale_start + 4.35, 2)))

    # Expand hits from stages
    hits = []
    stage_starts = []
    for s_idx, st in enumerate(cfg["stages"], start=1):
        stage_starts.append(float(st["startBeat"]))
        for item in st["hits"]:
            b, side = float(item[0]), str(item[1]).upper()
            hits.append({"b": b, "t": round(start_offset + b * beat_sec, 4), "side": side, "stage": s_idx})
    hits.sort(key=lambda x: x["b"])

    # Check beat spacing regularity per stage
    print(f"[AUDIT] {cfg.get('title', 'Episode')} | BPM={bpm} ({beats_per_bar}/4) | Beat={beat_sec:.4f}s | Hits={len(hits)}")
    print(f"[AUDIT] START_OFFSET={start_offset:.2f}s | FINALE_START={finale_start:.2f}s | DURATION={duration:.2f}s")
    for s_idx in range(1, len(cfg["stages"]) + 1):
        sh = [h["b"] for h in hits if h["stage"] == s_idx]
        gaps = sorted(set(round(sh[i+1] - sh[i], 3) for i in range(len(sh) - 1))) if len(sh) > 1 else []
        print(f"[AUDIT] Stage {s_idx}: {len(sh)} hits | beat gaps={gaps}")

    # Check forbidden awkward phrases
    blob = json.dumps(cfg, ensure_ascii=False)
    for bad in ("点个大赞", "给你点赞", "血栓", "排毒", "排湿", "第一关", "第二关", "第三关", "第1关", "第2关", "第3关", "第 1 关", "第 2 关", "第 3 关", "最后一关", "通关"):
        if bad in blob:
            print(f"[WARN] Forbidden/awkward phrase detected in config: '{bad}'! Please revise.")

    return {
        "bpm": bpm,
        "beat_sec": beat_sec,
        "beats_per_bar": beats_per_bar,
        "start_offset": start_offset,
        "total_beats": total_beats,
        "finale_start": finale_start,
        "duration": duration,
        "hits": hits,
        "stage_starts": stage_starts,
    }


def build_html(cfg: dict, cfg_dir: str) -> str:
    meta = audit_config(cfg)
    sp = cfg["sprites"]
    mascot_uri = load_image_data_uri(sp["base"], cfg_dir)
    thumb_uri = load_image_data_uri(sp["thumb"], cfg_dir)
    heads_cfg = sp.get("heads", {})
    head_uris = {k: load_image_data_uri(v, cfg_dir) for k, v in heads_cfg.items()}

    # Inject computed timing + sprites into runtime JSON payload
    payload = {
        "title": cfg["title"],
        "headerTitle": cfg.get("headerTitle", f"@运动员大胖橘 · {cfg['title']}"),
        "tag": cfg.get("tag", "科学居家微运动"),
        "subtitle": cfg.get("subtitle", ""),
        "scienceNote": cfg.get("scienceNote", ""),
        "scienceBanner": cfg.get("scienceBanner", ""),
        "actionType": cfg.get("actionType", "cheer_clap"),
        "bgStyle": cfg.get("bgStyle", "snow_bokeh"),
        "cardStyle": cfg.get("cardStyle", "xmas_garland"),
        "palette": cfg["palette"],
        "music": {
            "bpm": meta["bpm"],
            "beatSec": meta["beat_sec"],
            "beatsPerBar": meta["beats_per_bar"],
            "startOffset": meta["start_offset"],
            "totalBeats": meta["total_beats"],
            "finaleStart": meta["finale_start"],
            "duration": meta["duration"],
            "verses": int(cfg["music"].get("verses", 2)),
            "verseBeats": int(cfg["music"].get("verseBeats", 48)),
            "pickupNote": cfg["music"].get("pickupNote", "G4"),
            "groove": cfg["music"].get("groove", "waltz_sleigh"),
            "melody": cfg["music"]["melody"],
            "chords": cfg["music"]["chords"],
        },
        "hits": meta["hits"],
        "stages": [
            {
                "shortLabel": st["shortLabel"],
                "fullName": st["fullName"],
                "mantra": st["mantra"],
                "tip": st["tip"],
                "startBeat": float(st["startBeat"]),
            }
            for st in cfg["stages"]
        ],
        "labels": cfg.get("labels", {
            "leftLane": "L 左臂展",
            "rightLane": "R 右臂展",
            "bothLegend": "双臂·拍手",
            "singleLegend": "单臂·展开",
            "leftShort": "左臂",
            "rightShort": "右臂",
            "bothAction": "欢呼拍拍手",
            "leftAction": "左臂展开",
            "rightAction": "右臂展开",
            "leftPedal": "L 左臂展开",
            "rightPedal": "R 右臂展开",
            "idle": "坐稳准备",
        }),
        "hook": cfg["hook"],
        "finale": cfg["finale"],
        "scene": {
            "sofaW": float(sp.get("sofaW", 304)),
            "origW": float(sp.get("origW", 460)),
            "origH": float(sp.get("origH", 440)),
            "by": float(sp.get("by", 682)),
            "padTop": float(sp.get("padTop", 0)),
            "headCrop": sp.get("headCrop", [110, 0, 260, 252]),
            "neckPivot": sp.get("neckPivot", [230, 176]),
            "shoulderYRatio": float(sp.get("shoulderYRatio", 0.455)),
            "shoulderXRatio": float(sp.get("shoulderXRatio", 0.165)),
        },
    }

    p = cfg["palette"]
    is_dark_bg = bool(p.get("isDarkBg", False))
    page_bg = p.get("pageBg", "#FFF5F2" if is_dark_bg else "#F7F3EA")
    accent = p.get("both", "#C9302C")
    dur_str = f"{int(meta['duration']//60):02d}:{int(meta['duration']%60):02d}"

    payload_json = json.dumps(payload, ensure_ascii=False)
    head_uris_json = json.dumps(head_uris, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{cfg['title']}</title>
  <style>
    :root {{
      --bg: {page_bg};
      --card: #FFFFFF;
      --border: {p.get('uiBorder', '#E9D8CE')};
      --ink: #3B231E;
      --sub: #7D554C;
      --accent: {accent};
    }}
    * {{ box-sizing: border-box; }}
    html, body {{
      margin: 0; padding: 0; background: var(--bg); color: var(--ink);
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    }}
    .wrap {{ max-width: 960px; margin: 0 auto; padding: 14px 16px 24px; }}
    .hdr {{
      display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
      margin-bottom: 14px; padding-bottom: 12px; border-bottom: 1px solid var(--border);
    }}
    .hdr h1 {{ margin: 0; font-size: 18px; font-weight: 800; }}
    .hdr p {{ margin: 4px 0 0; font-size: 12.5px; color: var(--sub); }}
    .tag {{
      display: inline-block; font-size: 11px; font-weight: 700; color: #FFFDF8;
      background: var(--accent); padding: 2px 9px; border-radius: 999px; margin-left: 8px; vertical-align: middle;
    }}
    .grid {{ display: grid; grid-template-columns: minmax(290px, 366px) 1fr; gap: 18px; align-items: start; }}
    @media (max-width: 760px) {{ .grid {{ grid-template-columns: 1fr; }} }}
    .phone {{
      position: relative; width: 100%; aspect-ratio: 9 / 16; border-radius: 26px; overflow: hidden;
      background: {p['bgTop']}; border: 1.5px solid var(--border);
      box-shadow: 0 18px 42px rgba(90, 30, 26, 0.18);
    }}
    #videoCanvas {{ width: 100%; height: 100%; display: block; }}
    .start-mask {{
      position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center;
      gap: 14px; cursor: pointer; background: rgba(60, 20, 18, 0.28); backdrop-filter: blur(4px);
      transition: opacity 0.28s ease;
    }}
    .start-mask.hidden {{ opacity: 0; pointer-events: none; }}
    .play-big {{
      width: 72px; height: 72px; border-radius: 999px; border: 3px solid #FFE28A;
      background: var(--accent); color: #FFFDF8; cursor: pointer; display: grid; place-items: center;
      box-shadow: 0 10px 26px rgba(90, 20, 18, 0.35);
    }}
    .start-tip {{
      font-size: 13px; font-weight: 700; color: #3B231E; background: rgba(255, 253, 248, 0.96);
      padding: 6px 14px; border-radius: 999px; border: 1.5px solid var(--border);
    }}
    .panel {{
      background: var(--card); border: 1px solid var(--border); border-radius: 18px; padding: 16px;
      display: flex; flex-direction: column; gap: 13px;
    }}
    .row {{ display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }}
    .btn {{
      appearance: none; border: 1px solid var(--border); background: #FFFBF8; color: var(--ink);
      padding: 8px 13px; border-radius: 10px; font-size: 13px; font-weight: 700; cursor: pointer;
    }}
    .btn.primary {{ background: var(--accent); border-color: var(--accent); color: #fff; }}
    .btn.active {{ background: #FDECEB; border-color: var(--accent); color: var(--accent); }}
    .seek {{ width: 100%; accent-color: var(--accent); cursor: pointer; }}
    .meta {{ display: flex; justify-content: space-between; font-size: 12px; color: var(--sub); font-variant-numeric: tabular-nums; }}
    .info {{
      background: #FFF9F5; border: 1px solid var(--border); border-radius: 12px;
      padding: 11px 12px; font-size: 12.5px; line-height: 1.65; color: #5C3A32;
    }}
    body.export-mode {{ background: {p['bgTop']}; overflow: hidden; }}
    body.export-mode .wrap {{ max-width: none; padding: 0; margin: 0; }}
    body.export-mode .hdr, body.export-mode .panel, body.export-mode .start-mask {{ display: none !important; }}
    body.export-mode .grid {{ display: block; }}
    body.export-mode .phone {{
      width: 100vw; height: 100vh; max-width: calc(100vh * 9 / 16);
      margin: 0 auto; border-radius: 0; border: none; box-shadow: none;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hdr">
      <div>
        <h1>{cfg['title']} <span class="tag">{payload['tag']}</span></h1>
        <p>{payload['subtitle']}</p>
      </div>
      <div class="row"><button class="btn" id="btnPure">纯净全屏预览</button></div>
    </div>
    <div class="grid">
      <div class="phone">
        <canvas id="videoCanvas" width="720" height="1280"></canvas>
        <div class="start-mask" id="startMask">
          <button class="play-big" aria-label="播放"><svg width="26" height="26" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg></button>
          <div class="start-tip">点击试听 {int(meta['bpm'])} BPM · {len(meta['hits'])} 拍精准卡点</div>
        </div>
      </div>
      <div class="panel">
        <div class="row">
          <button class="btn primary" id="btnPlay">播放 / 暂停</button>
          <button class="btn" id="btnRestart">从头重播</button>
          <button class="btn" id="btnMute">静音：关</button>
          <button class="btn" id="btnSafe">抖音安全线：关</button>
        </div>
        <div>
          <input class="seek" id="seekBar" type="range" min="0" max="{meta['duration']}" step="0.05" value="0" />
          <div class="meta"><span id="timeLabel">00:00 / {dur_str}</span><span id="stageLabel">准备中 · {int(meta['bpm'])} BPM</span></div>
        </div>
        <div class="info"><strong>科学原理：</strong>{payload['scienceNote']}</div>
      </div>
    </div>
  </div>
  <script>
    (() => {{
      const CFG = {payload_json};
      const MASCOT_URI = "{mascot_uri}";
      const THUMBSUP_URI = "{thumb_uri}";
      const HEAD_URIS = {head_uris_json};

      const W = 720, H = 1280;
      const DURATION = CFG.music.duration;
      const BPM = CFG.music.bpm;
      const BEAT = CFG.music.beatSec;
      const BPB = CFG.music.beatsPerBar;
      const START_OFFSET = CFG.music.startOffset;
      const FINALE_START = CFG.music.finaleStart;
      const HITS = CFG.hits;
      const TOTAL_HITS = HITS.length;
      const C = CFG.palette;
      const L = CFG.labels;
      const SC = CFG.scene;

      const mascotImg = new Image(); let mascotReady = false;
      mascotImg.onload = () => {{ mascotReady = true; }};
      mascotImg.src = MASCOT_URI;

      const thumbsUpImg = new Image(); let thumbsReady = false;
      thumbsUpImg.onload = () => {{ thumbsReady = true; }};
      thumbsUpImg.src = THUMBSUP_URI;

      const HEAD_IMGS = {{}}; let headsLoaded = 0;
      const HEAD_KEYS = Object.keys(HEAD_URIS);
      HEAD_KEYS.forEach(k => {{
        const im = new Image();
        im.onload = () => {{ headsLoaded++; }};
        im.src = HEAD_URIS[k];
        HEAD_IMGS[k] = im;
      }});

      const canvas = document.getElementById('videoCanvas');
      const ctx = canvas.getContext('2d');
      const startMask = document.getElementById('startMask');
      const btnPlay = document.getElementById('btnPlay');
      const btnRestart = document.getElementById('btnRestart');
      const btnMute = document.getElementById('btnMute');
      const btnSafe = document.getElementById('btnSafe');
      const btnPure = document.getElementById('btnPure');
      const seekBar = document.getElementById('seekBar');
      const timeLabel = document.getElementById('timeLabel');
      const stageLabel = document.getElementById('stageLabel');

      const N = {{
        F3: 174.61, G3: 196.00, A3: 220.00, B3: 246.94,
        C4: 261.63, D4: 293.66, E4: 329.63, F4: 349.23, G4: 392.00, A4: 440.00, B4: 493.88,
        C5: 523.25, D5: 587.33, E5: 659.25, F5: 698.46, G5: 783.99, A5: 880.00, B5: 987.77,
        C6: 1046.50
      }};
      const CHORDS = {{
        C: [N.C4, N.E4, N.G4], F: [N.F4, N.A4, N.C5], G: [N.G3, N.B3, N.D4],
        G7: [N.G3, N.B3, N.D4, N.F4], Dm: [N.D4, N.F4, N.A4], Am: [N.A3, N.C4, N.E4], Em: [N.E4, N.G4, N.B4]
      }};
      function beatTime(b) {{ return START_OFFSET + b * BEAT; }}
      function noteFreq(n) {{ return typeof n === 'number' ? n : (N[n] || 440); }}

      // 100% Independent Steady BGM (ZERO sound events triggered by HITS!)
      function buildSoundEvents() {{
        const ev = [];
        ev.push({{ t: 0.16, fn: (a, at) => {{
          a.playFelt(N.C4, 1.4, 0.08, at); a.playFelt(N.E4, 1.4, 0.08, at + 0.06); a.playFelt(N.G4, 1.4, 0.08, at + 0.12);
          a.playBell(N.C6, 1.0, 0.06, at + 0.18); a.playSleighBell(0.065, at);
        }} }});
        ev.push({{ t: 1.48, fn: (a, at) => {{
          a.playFelt(N.F4, 1.2, 0.075, at); a.playFelt(N.A4, 1.2, 0.075, at + 0.06); a.playBell(N.G5, 0.9, 0.055, at + 0.14);
        }} }});

        // 3-2-1 woodblock count-in + optional pickup note at beat -1
        for (let i = 0; i < 3; i++) {{
          const t = beatTime(-3 + i);
          ev.push({{ t, fn: (a, at) => {{
            a.playWoodClick(0.24, 920 + i * 115, at);
            if (i === 2 && CFG.music.pickupNote) a.playMarimba(noteFreq(CFG.music.pickupNote), BEAT * 0.85, 0.20, at);
          }} }});
        }}

        const vBeats = CFG.music.verseBeats;
        const verses = CFG.music.verses;
        for (let v = 0; v < verses; v++) {{
          const base = v * vBeats;
          if (v > 0 && CFG.music.pickupNote) {{
            ev.push({{ t: beatTime(base - 1), fn: (a, at) => a.playMarimba(noteFreq(CFG.music.pickupNote), BEAT * 0.85, 0.21, at) }});
          }}
          for (let b = 0; b < vBeats; b++) {{
            const t = beatTime(base + b);
            const inBar = b % BPB;
            ev.push({{ t, fn: (a, at) => {{
              if (inBar === 0) {{
                a.playSoftKick(0.28, at);
                a.playSleighBell(0.072, at);
              }} else if (BPB === 4 && inBar === 2) {{
                a.playSoftKick(0.18, at);
                a.playWoodClick(0.14, 1140, at);
              }} else {{
                a.playWoodClick(0.13, inBar === 1 ? 1020 : 1140, at);
                a.playSleighBell(0.036, at);
              }}
            }} }});
          }}
          for (const [bo, ch] of CFG.music.chords) {{
            const t = beatTime(base + bo);
            const notes = CHORDS[ch] || CHORDS.C;
            ev.push({{ t, fn: (a, at) => {{
              a.playPluckBass(notes[0] * 0.5, BEAT * 2.1, 0.19, at);
              notes.forEach((f, idx) => a.playFelt(f, BEAT * 2.2, 0.082, at + idx * 0.015));
            }} }});
          }}
          for (const [bo, nt, durB] of CFG.music.melody) {{
            const t = beatTime(base + bo), freq = noteFreq(nt);
            ev.push({{ t, fn: (a, at) => {{
              a.playMarimba(freq, durB * BEAT, 0.24, at);
              if (v >= 1 && bo % BPB === 0) a.playBell(freq * 2, 0.52, 0.052, at);
            }} }});
          }}
        }}

        ev.push({{ t: FINALE_START + 0.05, fn: (a, at) => {{
          a.playSleighBell(0.075, at);
          [N.C5, N.E5, N.G5, N.C6].forEach((f, i) => {{
            a.playBell(f, 1.45, 0.085, at + i * 0.08);
            a.playFelt(f * 0.5, 1.6, 0.078, at + i * 0.06);
          }});
        }} }});
        return ev.sort((a, b) => a.t - b.t);
      }}
      const SOUND_EVENTS = buildSoundEvents();

      let audioCtx = null, masterGain = null, muted = false, liveSleighBuf = null;
      function ensureAudio() {{
        if (!audioCtx) {{
          audioCtx = new (window.AudioContext || window.webkitAudioContext)();
          const lp = audioCtx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 4800;
          masterGain = audioCtx.createGain(); masterGain.gain.value = muted ? 0 : 0.92;
          lp.connect(masterGain); masterGain.connect(audioCtx.destination);
          audioCtx._bus = lp;
          const nSb = Math.floor(audioCtx.sampleRate * 0.09);
          liveSleighBuf = audioCtx.createBuffer(1, nSb, audioCtx.sampleRate);
          const d = liveSleighBuf.getChannelData(0);
          for (let i = 0; i < nSb; i++) d[i] = ((Math.sin(i * 12.9898) * 43758.5453) % 1) * Math.pow(1 - i / nSb, 1.8);
        }}
        if (audioCtx.state === 'suspended') audioCtx.resume();
      }}
      const liveAudio = {{
        playSoftKick(v, at) {{ if (!audioCtx||muted) return; const t=Math.max(audioCtx.currentTime,at), o=audioCtx.createOscillator(), g=audioCtx.createGain(); o.type='sine'; o.frequency.setValueAtTime(118,t); o.frequency.exponentialRampToValueAtTime(48,t+0.13); g.gain.setValueAtTime(v,t); g.gain.exponentialRampToValueAtTime(0.001,t+0.18); o.connect(g); g.connect(audioCtx._bus); o.start(t); o.stop(t+0.2); }},
        playWoodClick(v, f, at) {{ if (!audioCtx||muted) return; const t=Math.max(audioCtx.currentTime,at), o=audioCtx.createOscillator(), g=audioCtx.createGain(); o.type='triangle'; o.frequency.setValueAtTime(f,t); o.frequency.exponentialRampToValueAtTime(f*0.65,t+0.045); g.gain.setValueAtTime(v,t); g.gain.exponentialRampToValueAtTime(0.001,t+0.06); o.connect(g); g.connect(audioCtx._bus); o.start(t); o.stop(t+0.07); }},
        playSleighBell(v, at) {{ if (!audioCtx||muted||!liveSleighBuf) return; const t=Math.max(audioCtx.currentTime,at), s=audioCtx.createBufferSource(), bp=audioCtx.createBiquadFilter(), g=audioCtx.createGain(); s.buffer=liveSleighBuf; bp.type='bandpass'; bp.frequency.value=6200; bp.Q.value=2.4; g.gain.setValueAtTime(v,t); g.gain.exponentialRampToValueAtTime(0.001,t+0.09); s.connect(bp); bp.connect(g); g.connect(audioCtx._bus); s.start(t); }},
        playPluckBass(f, d, v, at) {{ if (!audioCtx||muted) return; const t=Math.max(audioCtx.currentTime,at), o=audioCtx.createOscillator(), g=audioCtx.createGain(); o.type='triangle'; o.frequency.setValueAtTime(f,t); g.gain.setValueAtTime(0.001,t); g.gain.linearRampToValueAtTime(v,t+0.015); g.gain.exponentialRampToValueAtTime(0.001,t+d); o.connect(g); g.connect(audioCtx._bus); o.start(t); o.stop(t+d+0.03); }},
        playFelt(f, d, v, at) {{ if (!audioCtx||muted) return; const t=Math.max(audioCtx.currentTime,at), o=audioCtx.createOscillator(), g=audioCtx.createGain(); o.type='sine'; o.frequency.setValueAtTime(f,t); g.gain.setValueAtTime(0.001,t); g.gain.linearRampToValueAtTime(v,t+0.025); g.gain.exponentialRampToValueAtTime(0.001,t+d); o.connect(g); g.connect(audioCtx._bus); o.start(t); o.stop(t+d+0.04); }},
        playMarimba(f, d, v, at) {{ if (!audioCtx||muted) return; const t=Math.max(audioCtx.currentTime,at), o1=audioCtx.createOscillator(), o2=audioCtx.createOscillator(), g=audioCtx.createGain(), g2=audioCtx.createGain(); o1.type='sine'; o1.frequency.setValueAtTime(f,t); o2.type='triangle'; o2.frequency.setValueAtTime(f*2,t); g2.gain.value=0.16; const dur=Math.max(0.22,d); g.gain.setValueAtTime(0.001,t); g.gain.linearRampToValueAtTime(v,t+0.008); g.gain.exponentialRampToValueAtTime(0.001,t+dur); o1.connect(g); o2.connect(g2); g2.connect(g); g.connect(audioCtx._bus); o1.start(t); o2.start(t); o1.stop(t+dur+0.05); o2.stop(t+dur+0.05); }},
        playBell(f, d, v, at) {{ if (!audioCtx||muted) return; const t=Math.max(audioCtx.currentTime,at), o=audioCtx.createOscillator(), g=audioCtx.createGain(); o.type='sine'; o.frequency.setValueAtTime(f,t); g.gain.setValueAtTime(0.001,t); g.gain.linearRampToValueAtTime(v,t+0.008); g.gain.exponentialRampToValueAtTime(0.001,t+d); o.connect(g); g.connect(audioCtx._bus); o.start(t); o.stop(t+d+0.05); }}
      }};

      function clamp(v, lo, hi) {{ return Math.max(lo, Math.min(hi, v)); }}
      function easeOutCubic(x) {{ return 1 - Math.pow(1 - clamp(x, 0, 1), 3); }}
      function formatTime(s) {{ return `${{String(Math.floor(s/60)).padStart(2,'0')}}:${{String(Math.floor(s%60)).padStart(2,'0')}}`; }}
      function roundRectPath(c, x, y, w, h, r) {{
        c.beginPath(); c.moveTo(x+r,y); c.arcTo(x+w,y,x+w,y+h,r); c.arcTo(x+w,y+h,x,y+h,r); c.arcTo(x,y+h,x,y,r); c.arcTo(x,y,x+w,y,r); c.closePath();
      }}

      function getState(t) {{
        let count = 0, lastHit = null;
        for (const h of HITS) {{ if (t >= h.t - 0.008) {{ count++; lastHit = h; }} }}
        let stage = 1;
        for (let i = 0; i < CFG.stages.length; i++) {{
          if (t >= beatTime(CFG.stages[i].startBeat) - 0.01) stage = i + 1;
        }}
        const sinceLast = lastHit ? Math.max(0, t - lastHit.t) : 99;
        const counterPop = sinceLast < 0.22 ? 1 + 0.16 * Math.sin((sinceLast / 0.22) * Math.PI) : 1;
        const sideState = (want) => {{
          let bestImp = 0, bestBoth = false;
          for (const h of HITS) {{
            if (h.side !== want && h.side !== 'B') continue;
            const dt = t - h.t;
            if (dt < -0.045 || dt > 0.42) continue;
            let imp = 0;
            if (dt < 0) imp = easeOutCubic((dt + 0.045) / 0.045) * 0.65;
            else if (dt < 0.045) imp = 0.65 + 0.35 * easeOutCubic(dt / 0.045);
            else imp = Math.pow(1 - clamp((dt - 0.045) / 0.375, 0, 1), 1.5);
            if (imp > bestImp) {{ bestImp = imp; bestBoth = h.side === 'B'; }}
          }}
          return {{ impulse: bestImp, isBoth: bestBoth }};
        }};
        return {{ count, lastHit, sinceLast, counterPop, stage, left: sideState('L'), right: sideState('R') }};
      }}

      const SNOW = [[56,170,5.5,22],[148,68,4.2,16],[590,128,6.5,25],[668,250,5.0,18],[44,680,6.5,22],[674,710,5.5,20],[88,1135,7.0,17],[622,1140,5.8,23],[338,52,4.8,19],[472,1190,5.0,20],[218,1195,4.2,18],[648,935,5.2,17],[105,860,4.0,15],[615,650,4.5,21],[290,1110,4.8,16],[420,90,3.8,14]];
      const BOKEH = [[90,90,22],[635,92,26],[62,650,24],[660,665,22],[120,1170,30],[600,1165,28],[360,1195,24]];

      function drawBackground(t) {{
        const g = ctx.createLinearGradient(0, 0, 0, H);
        g.addColorStop(0, C.bgTop);
        if (C.bgMid) g.addColorStop(0.52, C.bgMid);
        g.addColorStop(1, C.bgBot);
        ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);

        if (CFG.bgStyle === 'snow_bokeh') {{
          const rad = ctx.createRadialGradient(W/2, 740, 40, W/2, 740, 470);
          rad.addColorStop(0, 'rgba(255, 126, 98, 0.28)'); rad.addColorStop(1, 'rgba(164, 33, 34, 0)');
          ctx.fillStyle = rad; ctx.fillRect(0, 0, W, H);
          ctx.save();
          for (let i = 0; i < BOKEH.length; i++) {{
            const [bx, by, br] = BOKEH[i], tw = 0.09 + 0.08 * Math.sin(t * 2.4 + i * 1.7);
            const bg = ctx.createRadialGradient(bx, by, 2, bx, by, br);
            bg.addColorStop(0, `rgba(255,232,150,${{tw*2.2}})`); bg.addColorStop(1, 'rgba(255,232,150,0)');
            ctx.fillStyle = bg; ctx.beginPath(); ctx.arc(bx, by, br, 0, Math.PI*2); ctx.fill();
          }}
          for (let i = 0; i < SNOW.length; i++) {{
            const [sx, sy0, sr, spd] = SNOW[i], sy = (sy0 + t * spd) % H, dx = Math.sin(t * 1.45 + i * 1.3) * 9;
            const alpha = 0.50 + 0.28 * Math.sin(t * 2.2 + i);
            ctx.fillStyle = `rgba(255,252,245,${{alpha}})`; ctx.beginPath(); ctx.arc(sx+dx, sy, sr, 0, Math.PI*2); ctx.fill();
            if (sr >= 5.5) {{
              ctx.strokeStyle = `rgba(255,244,214,${{alpha*0.7}})`; ctx.lineWidth = 1.4;
              ctx.beginPath(); ctx.moveTo(sx+dx-sr*1.45,sy); ctx.lineTo(sx+dx+sr*1.45,sy); ctx.moveTo(sx+dx,sy-sr*1.45); ctx.lineTo(sx+dx,sy+sr*1.45); ctx.stroke();
            }}
          }}
          ctx.restore();
        }} else if (CFG.bgStyle === 'dots') {{
          ctx.save(); ctx.fillStyle = C.patternCol || 'rgba(180,140,120,0.10)';
          for (let y = 24; y < H; y += 44) for (let x = 24; x < W; x += 44) {{ ctx.beginPath(); ctx.arc(x, y, 2.4, 0, Math.PI*2); ctx.fill(); }}
          ctx.restore();
        }} else if (CFG.bgStyle === 'grid') {{
          ctx.save(); ctx.strokeStyle = C.patternCol || 'rgba(140,160,130,0.10)'; ctx.lineWidth = 1;
          for (let x = 0; x < W; x += 48) {{ ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }}
          for (let y = 0; y < H; y += 48) {{ ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }}
          ctx.restore();
        }}
      }}

      function drawCardFrame(x, y, w, h, borderCol, t) {{
        ctx.save();
        ctx.shadowColor = C.isDarkBg ? 'rgba(102,14,16,0.28)' : 'rgba(90,70,50,0.08)';
        ctx.shadowBlur = 24; ctx.shadowOffsetY = 8;
        ctx.fillStyle = '#FFFFFF';
        roundRectPath(ctx, x, y, w, h, 24); ctx.fill();
        ctx.restore();

        if (CFG.cardStyle === 'xmas_garland') {{
          ctx.save();
          roundRectPath(ctx, x, y, w, h, 24); ctx.clip();
          ctx.fillStyle = '#FFF7EE'; ctx.fillRect(x, y, w, 13);
          const cols = ['#D93832', '#2A885E', '#F2B830'];
          for (let i = 0; i < 15; i++) {{
            ctx.globalAlpha = 0.65 + 0.35 * Math.sin(t * 5.2 + i * 0.9);
            ctx.fillStyle = cols[i % 3];
            ctx.beginPath(); ctx.arc(x + 36 + i * ((w - 72) / 14), y + 6.5, 4.3, 0, Math.PI*2); ctx.fill();
          }}
          ctx.restore();
          ctx.save();
          for (const [hx, hy, flip] of [[x+19,y+19,1],[x+w-19,y+19,-1]]) {{
            ctx.save(); ctx.translate(hx, hy); ctx.scale(flip, 1);
            ctx.fillStyle = '#2A885E';
            ctx.beginPath(); ctx.ellipse(-5, 2, 7.2, 3.8, -0.5, 0, Math.PI*2); ctx.fill();
            ctx.beginPath(); ctx.ellipse(5, 2, 7.2, 3.8, 0.5, 0, Math.PI*2); ctx.fill();
            ctx.fillStyle = '#D93832'; ctx.beginPath(); ctx.arc(0, 0, 3.7, 0, Math.PI*2); ctx.fill();
            ctx.restore();
          }}
          ctx.restore();
        }}
        ctx.strokeStyle = borderCol || C.cardBorder;
        ctx.lineWidth = borderCol ? 3.0 : 2.4;
        roundRectPath(ctx, x, y, w, h, 24); ctx.stroke();
      }}

      function drawTopBarAndHUD(t, st) {{
        const ink = C.isDarkBg ? C.inkOnRed : C.textMain;
        const sub = C.isDarkBg ? C.mutedOnRed : C.textSub;
        const hiBoth = C.isDarkBg ? C.goldBright : C.both;
        const hiSingle = C.isDarkBg ? C.mintGlow : C.singleDark;

        ctx.save();
        if (C.isDarkBg) {{ ctx.shadowColor = 'rgba(110,15,16,0.34)'; ctx.shadowBlur = 6; ctx.shadowOffsetY = 2; }}
        ctx.font = '800 20px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
        ctx.fillStyle = ink; ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
        ctx.fillText(CFG.headerTitle, 42, 118);
        ctx.font = '700 20px ui-monospace, SFMono-Regular, Menlo, monospace';
        ctx.fillStyle = hiBoth; ctx.textAlign = 'right';
        ctx.fillText(`${{formatTime(t)}} / ${{formatTime(DURATION)}}`, W - 42, 118);
        ctx.shadowColor = 'transparent';

        const totalW = W - 84, gap = 10, segW = (totalW - gap * 2) / 3, sy = 142;
        CFG.stages.forEach((seg, i) => {{
          const s = i === 0 ? 0 : beatTime(seg.startBeat);
          const e = i < CFG.stages.length - 1 ? beatTime(CFG.stages[i+1].startBeat) : DURATION;
          const x = 42 + i * (segW + gap), p = clamp((t - s) / (e - s), 0, 1);
          ctx.fillStyle = C.isDarkBg ? 'rgba(255,250,242,0.26)' : '#E7DDD3';
          roundRectPath(ctx, x, sy, segW, 6.5, 3.25); ctx.fill();
          if (p > 0.005) {{
            ctx.fillStyle = i === 1 ? hiSingle : hiBoth;
            roundRectPath(ctx, x, sy, Math.max(6.5, segW * p), 6.5, 3.25); ctx.fill();
          }}
          ctx.font = st.stage === i+1 ? '800 17px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif' : '500 16px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
          ctx.fillStyle = st.stage === i+1 ? hiBoth : sub; ctx.textAlign = 'center';
          ctx.fillText(seg.shortLabel, x + segW/2, sy + 20);
        }});

        if (C.isDarkBg) {{ ctx.shadowColor = 'rgba(110,15,16,0.32)'; ctx.shadowBlur = 8; ctx.shadowOffsetY = 2; }}
        ctx.font = '800 20.5px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
        ctx.fillStyle = st.stage === 2 ? hiSingle : hiBoth; ctx.textAlign = 'center';
        ctx.fillText(t >= FINALE_START ? CFG.finale.topStatus : CFG.stages[st.stage-1].fullName, W/2, 192);

        ctx.save(); ctx.translate(W/2 - 22, 244); ctx.scale(st.counterPop, st.counterPop);
        ctx.font = '900 72px ui-sans-serif, system-ui, -apple-system, sans-serif';
        ctx.fillStyle = ink; ctx.textAlign = 'right';
        ctx.fillText(String(st.count).padStart(2, '0'), 28, 0);
        ctx.restore();

        ctx.font = '600 32px ui-sans-serif, system-ui, -apple-system, sans-serif';
        ctx.fillStyle = sub; ctx.textAlign = 'left'; ctx.fillText(`/ ${{TOTAL_HITS}}`, W/2 + 16, 252);

        ctx.font = '600 18px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
        ctx.fillText('当前动作', 42, 222);
        let actText = t >= FINALE_START ? '全部完成' : L.idle, actCol = t >= FINALE_START ? hiBoth : ink;
        if (st.lastHit && st.sinceLast < 0.44) {{
          if (st.lastHit.side === 'B') {{ actText = L.bothAction; actCol = hiBoth; }}
          else if (st.lastHit.side === 'L') {{ actText = L.leftAction; actCol = hiSingle; }}
          else {{ actText = L.rightAction; actCol = hiSingle; }}
        }}
        ctx.font = '800 26px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
        ctx.fillStyle = actCol; ctx.fillText(actText, 42, 255);

        ctx.textAlign = 'right'; ctx.font = '600 18px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
        ctx.fillStyle = sub; ctx.fillText('节奏口诀', W - 42, 222);
        ctx.font = '700 21px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
        ctx.fillStyle = ink; ctx.fillText(CFG.stages[st.stage-1].mantra, W - 42, 255);
        ctx.restore();
      }}

      function drawRhythmCard(t, st) {{
        const cardX = 34, cardY = 292, cardW = W - 68, cardH = 344;
        ctx.save();
        drawCardFrame(cardX, cardY, cardW, cardH, null, t);
        const laneW = 148, laneTop = cardY + 50, laneH = 238, hitY = laneTop + laneH - 22;
        const lookahead = 1.85, pxPerSec = (hitY - (laneTop + 10)) / lookahead;
        const leftCx = W/2 - 90, rightCx = W/2 + 90;

        ctx.font = '800 22px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillStyle = st.left.impulse > 0.2 ? (st.left.isBoth ? C.both : C.singleDark) : C.textMain;
        ctx.fillText(L.leftLane, leftCx, cardY + 30);
        ctx.fillStyle = st.right.impulse > 0.2 ? (st.right.isBoth ? C.both : C.singleDark) : C.textMain;
        ctx.fillText(L.rightLane, rightCx, cardY + 30);

        const drawLegend = (lx, ly, pillCol, bgCol, text) => {{
          ctx.fillStyle = bgCol; roundRectPath(ctx, lx-56, ly-32, 112, 64, 15); ctx.fill();
          ctx.fillStyle = pillCol; roundRectPath(ctx, lx-26, ly-15, 52, 11, 5.5); ctx.fill();
          ctx.font = '700 16.5px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
          ctx.fillStyle = C.textMain; ctx.fillText(text, lx, ly + 15);
        }};
        drawLegend(122, laneTop+114, C.both, C.bothSoft, L.bothLegend);
        drawLegend(598, laneTop+114, C.single, C.singleSoft, L.singleLegend);

        const beatPos = (t - START_OFFSET) / BEAT;
        const inBarPos = ((beatPos % BPB) + BPB) % BPB;
        const downbeatGlow = (t >= START_OFFSET && t < FINALE_START && inBarPos < 0.35) ? (1 - inBarPos / 0.35) : 0;

        for (const cx of [leftCx, rightCx]) {{
          const lx = cx - laneW/2;
          ctx.fillStyle = C.laneBg; roundRectPath(ctx, lx, laneTop, laneW, laneH, 16); ctx.fill();
          ctx.strokeStyle = C.laneGrid; ctx.lineWidth = 1.2;
          for (let g = 1; g <= 4; g++) {{ const gy = laneTop + g*(laneH/5); ctx.beginPath(); ctx.moveTo(lx+12,gy); ctx.lineTo(lx+laneW-12,gy); ctx.stroke(); }}
          if (downbeatGlow > 0.05) {{
            ctx.strokeStyle = `rgba(245,189,56,${{downbeatGlow*0.55}})`; ctx.lineWidth = 8; ctx.lineCap = 'round';
            ctx.beginPath(); ctx.moveTo(lx+14,hitY); ctx.lineTo(lx+laneW-14,hitY); ctx.stroke();
          }}
          ctx.strokeStyle = C.hitLine; ctx.lineWidth = 3.5; ctx.lineCap = 'round';
          ctx.beginPath(); ctx.moveTo(lx+14,hitY); ctx.lineTo(lx+laneW-14,hitY); ctx.stroke();
        }}

        ctx.save(); ctx.beginPath(); ctx.rect(cardX, laneTop, cardW, laneH); ctx.clip();
        for (const h of HITS) {{
          if (h.side !== 'B') continue;
          const dt = h.t - t; if (dt > lookahead+0.1 || dt < -0.14) continue;
          const py = hitY - dt * pxPerSec;
          ctx.strokeStyle = 'rgba(217,56,50,0.48)'; ctx.lineWidth = 2.5; ctx.setLineDash([5,5]);
          ctx.beginPath(); ctx.moveTo(leftCx+laneW/2-4,py); ctx.lineTo(rightCx-laneW/2+4,py); ctx.stroke(); ctx.setLineDash([]);
        }}
        ctx.restore();

        const drawLaneNotes = (cx, isLeft) => {{
          const lx = cx - laneW/2;
          ctx.save(); roundRectPath(ctx, lx, laneTop, laneW, laneH, 16); ctx.clip();
          for (const h of HITS) {{
            if (!(isLeft ? (h.side==='L'||h.side==='B') : (h.side==='R'||h.side==='B'))) continue;
            const dt = h.t - t; if (dt > lookahead+0.12 || dt < -0.16) continue;
            const py = hitY - dt * pxPerSec, isBoth = h.side === 'B', nw = laneW - 28, nh = 24;
            const nx = cx - nw/2, ny = py - nh/2;
            ctx.globalAlpha = dt < 0 ? clamp(1 + dt/0.14, 0, 1) : 1;
            const hitPop = Math.abs(dt) < 0.065 ? 1 + 0.12*(1 - Math.abs(dt)/0.065) : 1;
            ctx.save(); ctx.translate(cx, py); ctx.scale(hitPop, hitPop); ctx.translate(-cx, -py);
            ctx.fillStyle = isBoth ? C.bothDark : C.singleDark; roundRectPath(ctx, nx, ny+3, nw, nh, 12); ctx.fill();
            ctx.fillStyle = isBoth ? C.both : C.single; roundRectPath(ctx, nx, ny, nw, nh, 12); ctx.fill();
            ctx.fillStyle = 'rgba(255,255,255,0.30)'; roundRectPath(ctx, nx+10, ny+3, nw-20, 6, 3); ctx.fill();
            ctx.restore();
          }}
          ctx.restore();
        }};
        drawLaneNotes(leftCx, true); drawLaneNotes(rightCx, false);

        for (const [cx, stS] of [[leftCx, st.left], [rightCx, st.right]]) {{
          if (stS.impulse <= 0.05) continue;
          ctx.save(); ctx.globalAlpha = stS.impulse * 0.72;
          ctx.fillStyle = stS.isBoth ? C.both : C.single;
          roundRectPath(ctx, cx-64-(1-stS.impulse)*8, hitY-12, 128+(1-stS.impulse)*16, 24, 12); ctx.fill();
          ctx.fillStyle = 'rgba(255,255,255,0.78)'; roundRectPath(ctx, cx-36, hitY-4, 72, 8, 4); ctx.fill();
          ctx.restore();
        }}

        ctx.font = '700 20px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
        ctx.fillStyle = C.textMain; ctx.textAlign = 'center';
        ctx.fillText(t >= FINALE_START ? CFG.finale.cardTip : CFG.stages[st.stage-1].tip, W/2, cardY + cardH - 25);
        ctx.restore();
      }}

      function drawArticulatedArm(shX, shY, side, aSt) {{
        const imp = aSt.impulse, active = imp > 0.14;
        const isClap = CFG.actionType === 'cheer_clap' && aSt.isBoth && active;
        const isStretch = CFG.actionType === 'stretch_up';
        const restX = shX - side * 12, restY = shY + 34;
        let tgtX = restX, tgtY = restY, ctrlX = shX + side * 14, ctrlY = shY + 24;

        if (isClap) {{
          tgtX = restX + (side * 11 - restX) * imp; tgtY = restY + (shY + 14 - restY) * imp;
          ctrlX = shX + side * (16 - imp * 6); ctrlY = shY + 36 - imp * 4;
        }} else if (isStretch) {{
          tgtX = restX + (shX + side * 26 - restX) * imp; tgtY = restY + (shY - 56 - restY) * imp;
          ctrlX = (shX + tgtX) * 0.5 + side * 16; ctrlY = (shY + tgtY) * 0.5;
        }} else {{
          tgtX = restX + (shX + side * 53 - restX) * imp; tgtY = restY + (shY - 17 - restY) * imp;
          ctrlX = (shX + tgtX) * 0.5 + side * (12 + imp * 8); ctrlY = (shY + tgtY) * 0.5 + (1 - imp) * 14 + imp * 10;
        }}

        const t0x = ctrlX - shX, t0y = ctrlY - shY, l0 = Math.hypot(t0x, t0y) || 1;
        const n0x = -t0y / l0, n0y = t0x / l0;
        const t1x = tgtX - ctrlX, t1y = tgtY - ctrlY, l1 = Math.hypot(t1x, t1y) || 1;
        const n1x = -t1y / l1, n1y = t1x / l1;
        const rSh = 14.2, rMid = 12.6, rWr = 11.2;
        const p0A = [shX+n0x*rSh, shY+n0y*rSh], p0B = [shX-n0x*rSh, shY-n0y*rSh];
        const p1A = [tgtX+n1x*rWr, tgtY+n1y*rWr], p1B = [tgtX-n1x*rWr, tgtY-n1y*rWr];
        const mNx = (n0x+n1x)*0.5, mNy = (n0y+n1y)*0.5, mL = Math.hypot(mNx, mNy) || 1;
        const cA = [ctrlX+(mNx/mL)*rMid, ctrlY+(mNy/mL)*rMid], cB = [ctrlX-(mNx/mL)*rMid, ctrlY-(mNy/mL)*rMid];

        ctx.save();
        const armPath = () => {{ ctx.beginPath(); ctx.moveTo(p0A[0],p0A[1]); ctx.quadraticCurveTo(cA[0],cA[1],p1A[0],p1A[1]); ctx.lineTo(p1B[0],p1B[1]); ctx.quadraticCurveTo(cB[0],cB[1],p0B[0],p0B[1]); ctx.closePath(); }};
        const grad = ctx.createLinearGradient(shX, shY, tgtX, tgtY);
        grad.addColorStop(0, '#FAAC53'); grad.addColorStop(1, '#FEBF72');
        ctx.fillStyle = grad; armPath(); ctx.fill();
        ctx.save(); armPath(); ctx.clip();
        ctx.strokeStyle = '#E28A38'; ctx.lineWidth = 4.4; ctx.lineCap = 'round';
        for (const u of [0.38, 0.62]) {{
          const bx = (1-u)*(1-u)*shX + 2*(1-u)*u*ctrlX + u*u*tgtX;
          const by = (1-u)*(1-u)*shY + 2*(1-u)*u*ctrlY + u*u*tgtY;
          ctx.beginPath(); ctx.moveTo(bx+(mNx/mL)*15, by+(mNy/mL)*15); ctx.lineTo(bx+(mNx/mL)*2, by+(mNy/mL)*2); ctx.stroke();
        }}
        ctx.restore();
        ctx.strokeStyle = C.outline || '#5B3E2B'; ctx.lineWidth = 2.3; ctx.lineCap = 'round';
        ctx.beginPath(); ctx.moveTo(p0A[0],p0A[1]); ctx.quadraticCurveTo(cA[0],cA[1],p1A[0],p1A[1]); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(p0B[0],p0B[1]); ctx.quadraticCurveTo(cB[0],cB[1],p1B[0],p1B[1]); ctx.stroke();

        ctx.save(); ctx.translate(tgtX, tgtY); ctx.rotate(Math.atan2(t1y, t1x));
        ctx.fillStyle = '#FFF7EA'; ctx.strokeStyle = C.outline || '#5B3E2B'; ctx.lineWidth = 2.3;
        ctx.beginPath(); ctx.ellipse(4, 0, 13.8, 12.2, 0, 0, Math.PI*2); ctx.fill(); ctx.stroke();
        ctx.fillStyle = '#FFF7EA'; ctx.beginPath(); ctx.ellipse(-3, 0, 6, 9.2, 0, 0, Math.PI*2); ctx.fill();
        if (!isClap && imp > 0.35) {{
          ctx.globalAlpha = clamp((imp - 0.35)/0.45, 0, 1); ctx.fillStyle = '#F7A6B8';
          ctx.beginPath(); ctx.ellipse(4,0,4.4,3.8,0,0,Math.PI*2); ctx.fill();
          ctx.beginPath(); ctx.arc(10.2,-4.4,2,0,Math.PI*2); ctx.fill();
          ctx.beginPath(); ctx.arc(11.9,0,2,0,Math.PI*2); ctx.fill();
          ctx.beginPath(); ctx.arc(10.2,4.4,2,0,Math.PI*2); ctx.fill();
        }}
        ctx.restore();
        if (active && !isClap) {{
          ctx.strokeStyle = aSt.isBoth ? (C.isDarkBg ? C.goldBright : C.both) : (C.isDarkBg ? C.mintGlow : C.single); ctx.lineWidth = 3.4; ctx.lineCap = 'round';
          ctx.globalAlpha = clamp(imp * 1.15, 0, 1); ctx.beginPath();
          if (isStretch) ctx.arc(tgtX, tgtY - 6, 20, -Math.PI*0.82, -Math.PI*0.18);
          else if (side < 0) ctx.arc(tgtX - 6, tgtY, 22, Math.PI*0.72, Math.PI*1.28);
          else ctx.arc(tgtX + 6, tgtY, 22, -Math.PI*0.28, Math.PI*0.28);
          ctx.stroke();
        }}
        ctx.restore();
      }}

      function drawAnklePumpLeg(hipX, hipY, side, aSt) {{
        const imp = aSt.impulse, active = imp > 0.14;
        const footX = hipX + side * (4 - imp * 2);
        const footY = hipY + 46 - imp * 11;
        ctx.save();
        // Cute chunky orange tabby leg
        const grad = ctx.createLinearGradient(hipX, hipY, footX, footY);
        grad.addColorStop(0, '#FAAC53'); grad.addColorStop(1, '#FEBF72');
        ctx.fillStyle = grad; ctx.strokeStyle = C.outline || '#5B3E2B'; ctx.lineWidth = 2.3;
        ctx.beginPath();
        ctx.moveTo(hipX - 18, hipY - 6);
        ctx.quadraticCurveTo(hipX - 20, hipY + 22, footX - 14, footY - 2);
        ctx.lineTo(footX + 14, footY - 2);
        ctx.quadraticCurveTo(hipX + 20, hipY + 22, hipX + 18, hipY - 6);
        ctx.closePath(); ctx.fill();
        // Tabby stripes on thigh/calf
        ctx.save(); ctx.clip();
        ctx.strokeStyle = '#E28A38'; ctx.lineWidth = 4.2; ctx.lineCap = 'round';
        const sxDir = side < 0 ? -1 : 1;
        for (const dy of [12, 24]) {{
          ctx.beginPath(); ctx.moveTo(hipX + sxDir*19, hipY + dy); ctx.lineTo(hipX + sxDir*5, hipY + dy + 2); ctx.stroke();
        }}
        ctx.restore();
        // Side leg outlines (open at hip so it merges seamlessly into torso)
        ctx.strokeStyle = C.outline || '#5B3E2B'; ctx.lineWidth = 2.3; ctx.lineCap = 'round';
        ctx.beginPath(); ctx.moveTo(hipX - 18, hipY); ctx.quadraticCurveTo(hipX - 19, hipY + 22, footX - 13, footY - 2); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(hipX + 18, hipY); ctx.quadraticCurveTo(hipX + 19, hipY + 22, footX + 13, footY - 2); ctx.stroke();

        // White sock cat foot flexing upward on ankle pump!
        ctx.save();
        ctx.translate(footX, footY);
        const rx = 15.5 + imp * 1.5;
        const ry = 13.5 + imp * 5.2;
        ctx.rotate(side * (0.10 - imp * 0.14));
        ctx.fillStyle = '#FFF8EC'; ctx.strokeStyle = C.outline || '#5B3E2B'; ctx.lineWidth = 2.3;
        ctx.beginPath(); ctx.ellipse(0, -imp * 4, rx, ry, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
        // Show cute pink paw pads when toes flex upward (dorsiflexion!)
        if (imp > 0.20) {{
          ctx.globalAlpha = clamp((imp - 0.20) / 0.45, 0, 1);
          ctx.fillStyle = '#F7A6B8';
          ctx.beginPath(); ctx.ellipse(0, 1 - imp * 4, 5.2, 4.4, 0, 0, Math.PI * 2); ctx.fill();
          ctx.beginPath(); ctx.arc(-5.8, -5.8 - imp * 4, 2.3, 0, Math.PI * 2); ctx.fill();
          ctx.beginPath(); ctx.arc(0, -7.8 - imp * 4, 2.5, 0, Math.PI * 2); ctx.fill();
          ctx.beginPath(); ctx.arc(5.8, -5.8 - imp * 4, 2.3, 0, Math.PI * 2); ctx.fill();
        }} else {{
          // Subtle toe creases when relaxed downward
          ctx.strokeStyle = C.outline || '#5B3E2B'; ctx.lineWidth = 1.6;
          ctx.beginPath(); ctx.moveTo(-4, 6); ctx.lineTo(-4, 11); ctx.moveTo(4, 6); ctx.lineTo(4, 11); ctx.stroke();
        }}
        ctx.restore();

        // Crisp upward flex indicator arc above flexed toes
        if (active) {{
          ctx.strokeStyle = aSt.isBoth ? (C.isDarkBg ? C.goldBright : C.both) : (C.isDarkBg ? C.mintGlow : C.single);
          ctx.lineWidth = 3.2; ctx.lineCap = 'round';
          ctx.globalAlpha = clamp(imp * 1.15, 0, 1);
          ctx.beginPath(); ctx.arc(footX, footY - 12 - imp * 5, 19, -Math.PI * 0.80, -Math.PI * 0.20); ctx.stroke();
        }}
        ctx.restore();
      }}

      function drawSideLens(cx, cy, label, aSt, side) {{
        const r = 64, imp = aSt.impulse, active = imp > 0.14;
        const ringCol = active ? (aSt.isBoth ? (C.isDarkBg ? C.goldBright : C.both) : (C.isDarkBg ? C.mintGlow : C.single)) : (C.isDarkBg ? 'rgba(255,245,238,0.72)' : '#E4D6C8');
        ctx.save();
        ctx.save(); ctx.shadowColor = C.isDarkBg ? 'rgba(98,12,14,0.28)' : 'rgba(90,70,50,0.09)'; ctx.shadowBlur = 16; ctx.shadowOffsetY = 5;
        ctx.fillStyle = '#FFFFFF'; ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI*2); ctx.fill(); ctx.restore();
        ctx.strokeStyle = ringCol; ctx.lineWidth = active ? 4.5 : 2.6;
        ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI*2); ctx.stroke();

        ctx.save(); ctx.beginPath(); ctx.arc(cx, cy, r - 2, 0, Math.PI*2); ctx.clip();
        if (active) {{ ctx.fillStyle = aSt.isBoth ? 'rgba(245,189,56,0.14)' : 'rgba(42,136,94,0.11)'; ctx.fillRect(cx-r,cy-r,r*2,r*2); }}
        if (CFG.actionType === 'cheer_clap' && aSt.isBoth && active) {{
          const gap = (1 - imp) * 24;
          ctx.save(); ctx.translate(cx, cy + 8);
          for (const dir of [-1, 1]) {{
            ctx.save(); ctx.translate(dir*(11+gap), 0); ctx.rotate(dir*(0.28 - imp*0.24));
            ctx.fillStyle = '#F9AC52'; ctx.strokeStyle = C.outline || '#5B3E2B'; ctx.lineWidth = 2.3;
            roundRectPath(ctx, dir<0?-36:-4, -10, 40, 20, 10); ctx.fill(); ctx.stroke();
            ctx.fillStyle = '#FFF7EA'; ctx.beginPath(); ctx.ellipse(0, 0, 12, 13.5, 0, 0, Math.PI*2); ctx.fill(); ctx.stroke();
            ctx.restore();
          }}
          ctx.strokeStyle = C.gold || '#F5BD38'; ctx.lineWidth = 3.2; ctx.lineCap = 'round';
          ctx.beginPath(); ctx.moveTo(0,-20); ctx.lineTo(0,-33); ctx.moveTo(-12,-16); ctx.lineTo(-22,-26); ctx.moveTo(12,-16); ctx.lineTo(22,-26); ctx.stroke();
          ctx.restore();
        }} else if (CFG.actionType === 'ankle_pump') {{
          // Side-view calf + ankle + foot flexing upward toward shin (勾脚尖)!
          ctx.save(); ctx.translate(cx, cy); ctx.scale(side < 0 ? 1 : -1, 1);
          // Bed line underneath
          ctx.strokeStyle = '#D7E5D1'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(-58, 34); ctx.lineTo(58, 34); ctx.stroke();
          // Horizontal calf resting on bed
          ctx.fillStyle = '#FAAC53'; ctx.strokeStyle = C.outline || '#5B3E2B'; ctx.lineWidth = 2.3;
          roundRectPath(ctx, -4, 4, 62, 26, 13); ctx.fill(); ctx.stroke();
          // Calf stripes
          ctx.strokeStyle = '#E28A38'; ctx.lineWidth = 3.5; ctx.lineCap = 'round';
          ctx.beginPath(); ctx.moveTo(18, 6); ctx.lineTo(18, 15); ctx.moveTo(32, 6); ctx.lineTo(32, 15); ctx.stroke();
          // Ankle pivot at (-4, 17): rest=-0.52 rad (toes relaxed outward), pump=+0.33 rad (toes hooked back toward shin!)
          ctx.save(); ctx.translate(-4, 17); ctx.rotate(-0.52 + imp * 0.85);
          ctx.fillStyle = '#FFF8EC'; ctx.strokeStyle = C.outline || '#5B3E2B'; ctx.lineWidth = 2.3;
          roundRectPath(ctx, -12, -34, 24, 42, 12); ctx.fill(); ctx.stroke();
          if (imp > 0.25) {{
            ctx.fillStyle = '#F7A6B8';
            ctx.beginPath(); ctx.ellipse(-7, -14, 3.2, 5.2, 0, 0, Math.PI*2); ctx.fill();
          }}
          ctx.restore();
          // Curved dorsiflexion arrow pointing clockwise back toward shin
          if (active) {{
            ctx.strokeStyle = aSt.isBoth ? C.both : C.single; ctx.lineWidth = 3.2; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
            ctx.beginPath(); ctx.arc(-4, 14, 42, -Math.PI*0.78, -Math.PI*0.44); ctx.stroke();
            ctx.beginPath(); ctx.moveTo(-2, -32); ctx.lineTo(7, -27); ctx.lineTo(0, -21); ctx.stroke();
          }}
          ctx.restore();
        }} else if (CFG.actionType === 'stretch_up') {{
          ctx.save(); ctx.translate(cx, cy); ctx.scale(side < 0 ? 1 : -1, 1);
          ctx.fillStyle = '#F9AC52'; ctx.strokeStyle = C.outline || '#5B3E2B'; ctx.lineWidth = 2.3;
          ctx.beginPath(); ctx.ellipse(28, 30, 28, 36, 0, 0, Math.PI*2); ctx.fill(); ctx.stroke();
          ctx.fillStyle = '#FFF9EF'; ctx.beginPath(); ctx.ellipse(36, 34, 15, 22, 0, 0, Math.PI*2); ctx.fill();
          ctx.save(); ctx.translate(6, 18); ctx.rotate(-0.55 + imp * 1.65);
          ctx.fillStyle = '#F9AC52'; ctx.strokeStyle = C.outline || '#5B3E2B'; ctx.lineWidth = 2.3;
          roundRectPath(ctx, -44, -10, 48, 20, 10); ctx.fill(); ctx.stroke();
          ctx.fillStyle = '#FFF7EA'; ctx.beginPath(); ctx.ellipse(-42, 0, 11.5, 9.5, 0, 0, Math.PI*2); ctx.fill(); ctx.stroke();
          ctx.restore();
          if (active) {{
            ctx.strokeStyle = aSt.isBoth ? C.both : C.single; ctx.lineWidth = 3.2; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
            ctx.beginPath(); ctx.moveTo(-38,-12); ctx.lineTo(-38,-32); ctx.moveTo(-44,-25); ctx.lineTo(-38,-32); ctx.lineTo(-32,-25); ctx.stroke();
          }}
          ctx.restore();
        }} else {{
          ctx.save(); ctx.translate(cx, cy); ctx.scale(side < 0 ? 1 : -1, 1);
          ctx.fillStyle = '#F9AC52'; ctx.strokeStyle = C.outline || '#5B3E2B'; ctx.lineWidth = 2.3;
          ctx.beginPath(); ctx.ellipse(32, 24, 30, 38, 0, 0, Math.PI*2); ctx.fill(); ctx.stroke();
          ctx.fillStyle = '#FFF9EF'; ctx.beginPath(); ctx.ellipse(40, 28, 16, 24, 0, 0, Math.PI*2); ctx.fill();
          ctx.save(); ctx.translate(10, 14); ctx.rotate(-0.58 + imp * 0.92);
          ctx.fillStyle = '#F9AC52'; ctx.strokeStyle = C.outline || '#5B3E2B'; ctx.lineWidth = 2.3;
          roundRectPath(ctx, -44, -10, 48, 20, 10); ctx.fill(); ctx.stroke();
          ctx.fillStyle = '#FFF7EA'; ctx.beginPath(); ctx.ellipse(-42, 0, 11.5, 9.5, 0, 0, Math.PI*2); ctx.fill(); ctx.stroke();
          ctx.restore();
          if (active) {{
            ctx.strokeStyle = C.single; ctx.lineWidth = 3.2; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
            ctx.beginPath(); ctx.moveTo(-18,-22); ctx.lineTo(-34,-22); ctx.moveTo(-27,-28); ctx.lineTo(-34,-22); ctx.lineTo(-27,-16); ctx.stroke();
          }}
          ctx.restore();
        }}
        ctx.restore();

        if (C.isDarkBg) {{ ctx.shadowColor = 'rgba(102,12,14,0.35)'; ctx.shadowBlur = 5; ctx.shadowOffsetY = 1.5; }}
        ctx.font = '800 19.5px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
        ctx.fillStyle = active ? (aSt.isBoth ? (C.isDarkBg ? C.goldBright : C.both) : (C.isDarkBg ? C.mintGlow : C.singleDark)) : (C.isDarkBg ? C.subOnRed : C.textSub);
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText(active ? (aSt.isBoth ? L.bothAction : (side < 0 ? L.leftAction : L.rightAction)) : `${{label}}准备`, cx, cy + r + 21);
        ctx.restore();
      }}

      function drawMascotScene(t, st) {{
        const cx = W / 2, sofaW = SC.sofaW, sofaH = Math.round(sofaW * (SC.origH / SC.origW)), by = SC.by;
        const sx = sofaW / SC.origW, sy = sofaH / SC.origH, padTop = SC.padTop;
        const beatPhase = Math.max(0, (t - START_OFFSET) / BEAT);
        const beatPulse = (t >= START_OFFSET && t < FINALE_START) ? Math.pow(Math.max(0, Math.cos(beatPhase * Math.PI)), 4) : 0;
        const isFin = t >= FINALE_START && thumbsReady;

        ctx.save();
        ctx.fillStyle = C.isDarkBg ? 'rgba(92,12,14,0.24)' : 'rgba(90,70,50,0.09)';
        ctx.beginPath(); ctx.ellipse(cx, by + sofaH - 2, 144, 15, 0, 0, Math.PI*2); ctx.fill();

        if (mascotReady) {{
          ctx.save(); ctx.translate(cx, by + sofaH);
          if (isFin) {{
            const fu = clamp((t - FINALE_START) / 0.45, 0, 1), pop = 1 + 0.06 * Math.sin(fu * Math.PI);
            ctx.scale(pop, pop);
            ctx.drawImage(thumbsUpImg, -sofaW/2, -sofaH - padTop*sy, sofaW, (SC.origH + padTop)*sy);
          }} else {{
            const breath = Math.sin(t * 2.8) * 0.004;
            ctx.save(); ctx.scale(1 + breath, 1 - breath * 0.6);
            ctx.drawImage(mascotImg, -sofaW/2, -sofaH, sofaW, sofaH);
            ctx.restore();

            const lImp = st.left.impulse, rImp = st.right.impulse, maxImp = Math.max(lImp, rImp);
            const isBothHit = (lImp > 0.14 && st.left.isBoth) || (rImp > 0.14 && st.right.isBoth);

            if (HEAD_KEYS.length >= 4 && headsLoaded >= 4) {{
              let exprKey = 'cool';
              const isBlink = ((t % 3.4) > 3.24 && (t % 3.4) < 3.36);
              if (t < 2.2) exprKey = isBlink ? 'soft' : 'cool';
              else if (t < START_OFFSET) exprKey = 'soft';
              else if (isBothHit && maxImp > 0.22) exprKey = 'open';
              else if (st.stage === 3) exprKey = (maxImp > 0.26 || st.count % 2 === 0) ? 'open' : 'wide';
              else if (st.stage === 2) exprKey = maxImp > 0.28 ? 'wide' : 'soft';
              else exprKey = maxImp > 0.24 ? 'open' : 'soft';

              let headAngle = Math.sin(t*2.4)*0.025, headNodY = Math.sin(t*4.8)*1.5, sqX = 1, sqY = 1;
              if (t >= START_OFFSET) {{
                const wave = Math.sin((beatPhase / BPB) * Math.PI * 2) * 0.044;
                const tilt = (rImp - lImp) * 0.068 + (isBothHit ? Math.sin(st.count * 2.1) * 0.045 * maxImp : 0);
                headAngle = clamp(wave + tilt, -0.085, 0.085);
                headNodY = beatPulse * 3.8 + maxImp * 2.8 - (1 - maxImp) * 1.0;
                sqX = 1 + maxImp * 0.024 + beatPulse * 0.012;
                sqY = 1 - maxImp * 0.019 - beatPulse * 0.010;
              }}
              const [hcX, hcY, hcW, hcH] = SC.headCrop, [npX, npY] = SC.neckPivot;
              const pivY = -sofaH + npY * sy;
              ctx.save(); ctx.translate(0, pivY + headNodY); ctx.rotate(headAngle); ctx.scale(sqX, sqY);
              ctx.drawImage(HEAD_IMGS[exprKey], (hcX - npX)*sx, (hcY - padTop - npY)*sy, hcW*sx, hcH*sy);
              ctx.restore();
            }}

            const shY = -sofaH + sofaH * SC.shoulderYRatio, shOffX = sofaW * SC.shoulderXRatio;
            if (CFG.actionType === 'ankle_pump') {{
              drawAnklePumpLeg(-shOffX, shY, -1, st.left);
              drawAnklePumpLeg( shOffX, shY,  1, st.right);
            }} else {{
              drawArticulatedArm(-shOffX, shY, -1, st.left);
              drawArticulatedArm( shOffX, shY,  1, st.right);
            }}

            if (CFG.actionType === 'cheer_clap' && isBothHit && maxImp > 0.35) {{
              const bu = clamp((maxImp - 0.35) / 0.65, 0, 1);
              ctx.save(); ctx.translate(0, shY + 12); ctx.globalAlpha = bu * 0.96;
              ctx.strokeStyle = C.gold || '#F5BD38'; ctx.lineWidth = 3.2; ctx.lineCap = 'round';
              for (let k = 0; k < 6; k++) {{
                const a = (k/6)*Math.PI*2 + 0.3, r0 = 16 + (1-bu)*6, r1 = 26 + bu*8;
                ctx.beginPath(); ctx.moveTo(Math.cos(a)*r0, Math.sin(a)*r0); ctx.lineTo(Math.cos(a)*r1, Math.sin(a)*r1); ctx.stroke();
              }}
              ctx.restore();
            }}
          }}
          ctx.restore();
        }}

        // Floating music notes
        if (t >= START_OFFSET && t < FINALE_START && st.lastHit && st.sinceLast <= 0.72) {{
          const isBoth = st.lastHit.side === 'B';
          if (isBoth || st.count % 2 === 0) {{
            const u = clamp(st.sinceLast / 0.72, 0, 1), alpha = u < 0.18 ? u/0.18 : 1 - (u-0.18)/0.82;
            const rise = easeOutCubic(u)*32, sway = Math.sin(u*Math.PI*2)*5;
            const side = st.lastHit.side === 'L' ? -1 : (st.lastHit.side === 'R' ? 1 : (st.count % 2 === 0 ? -1 : 1));
            ctx.save(); ctx.globalAlpha = alpha * 0.96;
            ctx.fillStyle = isBoth ? (C.isDarkBg ? C.goldBright : C.both) : (C.isDarkBg ? C.mintGlow : C.single);
            ctx.font = '900 28px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
            ctx.textAlign = 'center'; ctx.fillText(isBoth ? '♫' : '♪', cx + side*126 + sway, by + 12 - rise);
            if (isBoth) {{ ctx.font = '800 22px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif'; ctx.fillStyle = C.isDarkBg ? '#FFFDF8' : (C.gold || '#F5BD38'); ctx.fillText('✦', cx - side*124 - sway*0.8, by + 24 - rise*0.85); }}
            ctx.restore();
          }}
        }}

        drawSideLens(106, 826, L.leftShort, st.left, -1);
        drawSideLens(614, 826, L.rightShort, st.right, 1);

        const drawPedal = (px, py, text, aSt, dir) => {{
          const active = aSt.impulse > 0.14, isBoth = aSt.isBoth && active;
          ctx.save(); ctx.translate(px, py - aSt.impulse * 6); ctx.rotate(dir * aSt.impulse * 0.05);
          ctx.shadowColor = C.isDarkBg ? 'rgba(92,12,14,0.25)' : 'rgba(90,70,50,0.08)'; ctx.shadowBlur = 10; ctx.shadowOffsetY = 4;
          ctx.fillStyle = active ? (isBoth ? (C.isDarkBg ? C.gold : C.both) : C.single) : '#FFFDF9';
          ctx.strokeStyle = active ? (isBoth ? (C.isDarkBg ? C.goldBright : C.both) : (C.isDarkBg ? C.mintGlow : C.single)) : (C.isDarkBg ? 'rgba(255,232,222,0.9)' : C.cardBorder);
          ctx.lineWidth = 2.4; roundRectPath(ctx, -78, -22, 156, 44, 15); ctx.fill(); ctx.stroke();
          ctx.shadowColor = 'transparent';
          ctx.font = '800 21px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
          ctx.fillStyle = active ? (isBoth && C.isDarkBg ? C.goldDark : '#FFFFFF') : (C.isDarkBg ? '#9E2A26' : C.textSub);
          ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
          ctx.fillText(isBoth ? L.bothAction : text, 0, 1);
          ctx.restore();
        }};
        drawPedal(cx - 94, 1008, L.leftPedal, st.left, -1);
        drawPedal(cx + 94, 1008, L.rightPedal, st.right, 1);

        if (C.isDarkBg) {{ ctx.shadowColor = 'rgba(98,12,14,0.35)'; ctx.shadowBlur = 5; ctx.shadowOffsetY = 1.5; }}
        ctx.font = '700 18.5px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
        ctx.fillStyle = C.isDarkBg ? C.goldBright : C.both;
        ctx.textAlign = 'center'; ctx.fillText(CFG.scienceBanner, W/2, 1058);
        ctx.restore();
      }}

      function drawOpeningAndFinale(t) {{
        const bx = 34, by = 292, bw = W - 68, bh = 344;
        if (t < 2.85) {{
          const fadeOut = t > 2.38 ? (1 - clamp((t - 2.38)/0.45, 0, 1)) : 1.0;
          const enterPop = t < 0.35 ? (0.94 + 0.06 * easeOutCubic(t/0.35)) : 1.0;
          ctx.save(); ctx.globalAlpha = fadeOut;
          ctx.translate(W/2, by+bh/2); ctx.scale(enterPop, enterPop); ctx.translate(-W/2, -(by+bh/2));
          drawCardFrame(bx, by, bw, bh, C.gold || C.both, t);
          ctx.font = '800 22.5px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
          const pw = ctx.measureText(CFG.hook.pill).width + 44;
          ctx.fillStyle = C.bothSoft; roundRectPath(ctx, (W-pw)/2, by+30, pw, 44, 22); ctx.fill();
          ctx.fillStyle = C.both; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
          ctx.fillText(CFG.hook.pill, W/2, by+52);
          ctx.font = '900 32px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
          ctx.fillStyle = C.textMain; ctx.fillText(CFG.hook.headline, W/2, by+118);
          ctx.fillStyle = '#FFF7F2'; roundRectPath(ctx, bx+42, by+154, bw-84, 112, 16); ctx.fill();
          ctx.font = '700 21px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
          ctx.fillStyle = C.textMain; ctx.textAlign = 'left';
          ctx.fillText(CFG.hook.step1, bx+64, by+189);
          ctx.fillText(CFG.hook.step2, bx+64, by+234);
          const p = clamp(t/2.38, 0, 1), barW = 280, barX = (W-barW)/2, barY = by+308;
          ctx.fillStyle = '#EBD7CA'; roundRectPath(ctx, barX, barY, barW, 8, 4); ctx.fill();
          ctx.fillStyle = C.both; roundRectPath(ctx, barX, barY, Math.max(8, barW*(1-p)), 8, 4); ctx.fill();
          ctx.font = '700 18px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
          ctx.fillStyle = C.textSub; ctx.textAlign = 'center'; ctx.fillText(CFG.hook.sub, W/2, by+288);
          ctx.restore();
          return;
        }}
        const until = START_OFFSET - t;
        if (until > -0.45 && until < BEAT * 3.15) {{
          let label = '', frac = 0;
          if (until > BEAT*2) {{ label = '3'; frac = (BEAT*3 - until)/BEAT; }}
          else if (until > BEAT) {{ label = '2'; frac = (BEAT*2 - until)/BEAT; }}
          else if (until > 0) {{ label = '1'; frac = (BEAT - until)/BEAT; }}
          else {{ label = 'GO!'; frac = (-until)/0.45; }}
          const pop = 1 + 0.25 * Math.sin(clamp(frac,0,1)*Math.PI);
          ctx.save(); ctx.globalAlpha = until < 0 ? 1 - clamp(-until/0.45,0,1) : 1;
          ctx.translate(W/2, 464); ctx.scale(pop, pop);
          ctx.fillStyle = label === 'GO!' ? C.both : C.single;
          ctx.beginPath(); ctx.arc(0, 0, 54, 0, Math.PI*2); ctx.fill();
          ctx.font = '900 44px ui-sans-serif, system-ui, sans-serif'; ctx.fillStyle = '#FFFFFF';
          ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(label, 0, 2);
          ctx.restore();
        }}
        if (t >= FINALE_START) {{
          const u = clamp((t - FINALE_START)/0.45, 0, 1), pop = 0.92 + 0.08 * easeOutCubic(u);
          ctx.save(); ctx.globalAlpha = u;
          ctx.translate(W/2, by+bh/2); ctx.scale(pop, pop); ctx.translate(-W/2, -(by+bh/2));
          drawCardFrame(bx, by, bw, bh, C.gold || C.both, t);
          ctx.fillStyle = '#FFFFFF'; ctx.beginPath();
          ctx.moveTo(W/2-16, by+bh-1); ctx.lineTo(W/2+16, by+bh-1); ctx.lineTo(W/2, by+bh+15); ctx.closePath(); ctx.fill();
          ctx.strokeStyle = C.gold || C.both; ctx.lineWidth = 3.2; ctx.beginPath();
          ctx.moveTo(W/2-16, by+bh); ctx.lineTo(W/2, by+bh+15); ctx.lineTo(W/2+16, by+bh); ctx.stroke();
          ctx.font = '800 22px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
          const bwPill = ctx.measureText(CFG.finale.badge).width + 48;
          ctx.fillStyle = C.bothSoft; roundRectPath(ctx, (W-bwPill)/2, by+38, bwPill, 44, 22); ctx.fill();
          ctx.fillStyle = C.both; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
          ctx.fillText(CFG.finale.badge, W/2, by+60);
          ctx.font = '900 37px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
          ctx.fillStyle = C.textMain; ctx.fillText(CFG.finale.headline, W/2, by+150);
          ctx.font = '800 27px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
          ctx.fillStyle = C.both; ctx.fillText(CFG.finale.encourage, W/2, by+218);
          ctx.font = '600 20px -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif';
          ctx.fillStyle = C.textSub; ctx.fillText(CFG.finale.footer, W/2, by+282);
          ctx.restore();
        }}
      }}

      let showSafe = false;
      function renderFrame(t) {{
        ctx.clearRect(0, 0, W, H);
        const st = getState(t);
        drawBackground(t); drawTopBarAndHUD(t, st); drawRhythmCard(t, st);
        drawMascotScene(t, st); drawOpeningAndFinale(t);
        if (showSafe) {{
          ctx.save(); ctx.fillStyle = 'rgba(255,255,255,0.16)';
          ctx.fillRect(0,0,W,100); ctx.fillRect(612,590,W-612,480); ctx.fillRect(0,1082,W,H-1082);
          ctx.restore();
        }}
      }}

      let playing = false, playT = 0, playOriginCtx = 0, nextEvIdx = 0;
      const SCHED_AHEAD = 0.085;
      function syncEvIdx(t) {{ nextEvIdx = 0; while (nextEvIdx < SOUND_EVENTS.length && SOUND_EVENTS[nextEvIdx].t < t - 0.005) nextEvIdx++; }}
      function updateUI(t) {{
        seekBar.value = t.toFixed(2);
        timeLabel.textContent = `${{formatTime(t)}} / ${{formatTime(DURATION)}}`;
        const st = getState(t);
        stageLabel.textContent = t >= FINALE_START ? `全部完成 · ${{TOTAL_HITS}}/${{TOTAL_HITS}}` : `第 ${{st.stage}} 阶段 · ${{st.count}}/${{TOTAL_HITS}}`;
      }}
      function tick() {{
        if (playing && audioCtx) {{
          playT = Math.max(0, audioCtx.currentTime - playOriginCtx);
          if (playT >= DURATION) {{ playT = DURATION; playing = false; }}
          else {{
            while (nextEvIdx < SOUND_EVENTS.length && SOUND_EVENTS[nextEvIdx].t <= playT + SCHED_AHEAD) {{
              const ev = SOUND_EVENTS[nextEvIdx]; ev.fn(liveAudio, playOriginCtx + ev.t); nextEvIdx++;
            }}
          }}
          renderFrame(playT); updateUI(playT);
        }}
        requestAnimationFrame(tick);
      }}
      function startPlay() {{ ensureAudio(); startMask.classList.add('hidden'); if (playT >= DURATION - 0.1) playT = 0; playOriginCtx = audioCtx.currentTime - playT; syncEvIdx(playT); playing = true; }}
      startMask.onclick = startPlay;
      btnPlay.onclick = () => {{ if (playing) playing = false; else startPlay(); }};
      btnRestart.onclick = () => {{ playT = 0; startPlay(); }};
      btnMute.onclick = () => {{ muted = !muted; if (masterGain) masterGain.gain.value = muted ? 0 : 0.92; btnMute.textContent = muted ? '静音：开' : '静音：关'; btnMute.classList.toggle('active', muted); }};
      btnSafe.onclick = () => {{ showSafe = !showSafe; btnSafe.textContent = showSafe ? '抖音安全线：开' : '抖音安全线：关'; btnSafe.classList.toggle('active', showSafe); renderFrame(playT); }};
      btnPure.onclick = () => document.body.classList.toggle('export-mode');
      seekBar.oninput = () => {{ playT = parseFloat(seekBar.value); if (audioCtx) playOriginCtx = audioCtx.currentTime - playT; syncEvIdx(playT); renderFrame(playT); updateUI(playT); }};

      window.__EXPORT_API__ = {{
        duration: DURATION,
        prepareHiRes(scale = 1.5) {{ document.body.classList.add('export-mode'); canvas.width = Math.round(W*scale); canvas.height = Math.round(H*scale); ctx.setTransform(scale,0,0,scale,0,0); }},
        renderAt(t) {{ renderFrame(t); }},
        async renderOfflineWavBase64() {{
          const sr = 44100, off = new OfflineAudioContext(2, Math.ceil((DURATION + 0.25) * sr), sr);
          const lp = off.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 4800;
          const mg = off.createGain(); mg.gain.value = 0.92; lp.connect(mg); mg.connect(off.destination);
          const nSb = Math.floor(sr*0.09), sbBuf = off.createBuffer(1, nSb, sr), sbD = sbBuf.getChannelData(0);
          for (let i = 0; i < nSb; i++) sbD[i] = ((Math.sin(i*12.9898)*43758.5453)%1)*Math.pow(1-i/nSb, 1.8);
          const offAudio = {{
            playSoftKick: (v,t) => {{ const o=off.createOscillator(),g=off.createGain(); o.type='sine'; o.frequency.setValueAtTime(118,t); o.frequency.exponentialRampToValueAtTime(48,t+0.13); g.gain.setValueAtTime(v,t); g.gain.exponentialRampToValueAtTime(0.001,t+0.18); o.connect(g); g.connect(lp); o.start(t); o.stop(t+0.2); }},
            playWoodClick: (v,f,t) => {{ const o=off.createOscillator(),g=off.createGain(); o.type='triangle'; o.frequency.setValueAtTime(f,t); o.frequency.exponentialRampToValueAtTime(f*0.65,t+0.045); g.gain.setValueAtTime(v,t); g.gain.exponentialRampToValueAtTime(0.001,t+0.06); o.connect(g); g.connect(lp); o.start(t); o.stop(t+0.07); }},
            playSleighBell: (v,t) => {{ const s=off.createBufferSource(),bp=off.createBiquadFilter(),g=off.createGain(); s.buffer=sbBuf; bp.type='bandpass'; bp.frequency.value=6200; bp.Q.value=2.4; g.gain.setValueAtTime(v,t); g.gain.exponentialRampToValueAtTime(0.001,t+0.09); s.connect(bp); bp.connect(g); g.connect(lp); s.start(t); }},
            playPluckBass: (f,d,v,t) => {{ const o=off.createOscillator(),g=off.createGain(); o.type='triangle'; o.frequency.setValueAtTime(f,t); g.gain.setValueAtTime(0.001,t); g.gain.linearRampToValueAtTime(v,t+0.015); g.gain.exponentialRampToValueAtTime(0.001,t+d); o.connect(g); g.connect(lp); o.start(t); o.stop(t+d+0.03); }},
            playFelt: (f,d,v,t) => {{ const o=off.createOscillator(),g=off.createGain(); o.type='sine'; o.frequency.setValueAtTime(f,t); g.gain.setValueAtTime(0.001,t); g.gain.linearRampToValueAtTime(v,t+0.025); g.gain.exponentialRampToValueAtTime(0.001,t+d); o.connect(g); g.connect(lp); o.start(t); o.stop(t+d+0.04); }},
            playMarimba: (f,d,v,t) => {{ const o1=off.createOscillator(),o2=off.createOscillator(),g=off.createGain(),g2=off.createGain(); o1.type='sine'; o1.frequency.setValueAtTime(f,t); o2.type='triangle'; o2.frequency.setValueAtTime(f*2,t); g2.gain.value=0.16; const dur=Math.max(0.22,d); g.gain.setValueAtTime(0.001,t); g.gain.linearRampToValueAtTime(v,t+0.008); g.gain.exponentialRampToValueAtTime(0.001,t+dur); o1.connect(g); o2.connect(g2); g2.connect(g); g.connect(lp); o1.start(t); o2.start(t); o1.stop(t+dur+0.05); o2.stop(t+dur+0.05); }},
            playBell: (f,d,v,t) => {{ const o=off.createOscillator(),g=off.createGain(); o.type='sine'; o.frequency.setValueAtTime(f,t); g.gain.setValueAtTime(0.001,t); g.gain.linearRampToValueAtTime(v,t+0.008); g.gain.exponentialRampToValueAtTime(0.001,t+d); o.connect(g); g.connect(lp); o.start(t); o.stop(t+d+0.05); }}
          }};
          for (const ev of SOUND_EVENTS) ev.fn(offAudio, ev.t);
          const rendered = await off.startRendering(), ch0 = rendered.getChannelData(0), ch1 = rendered.getChannelData(1), n = rendered.length;
          const wavBuf = new ArrayBuffer(44 + n*4), view = new DataView(wavBuf);
          const ws = (o, s) => {{ for (let i = 0; i < s.length; i++) view.setUint8(o+i, s.charCodeAt(i)); }};
          ws(0,'RIFF'); view.setUint32(4,36+n*4,true); ws(8,'WAVE'); ws(12,'fmt ');
          view.setUint32(16,16,true); view.setUint16(20,1,true); view.setUint16(22,2,true);
          view.setUint32(24,sr,true); view.setUint32(28,sr*4,true); view.setUint16(32,4,true); view.setUint16(34,16,true);
          ws(36,'data'); view.setUint32(40,n*4,true);
          let pos = 44;
          for (let i = 0; i < n; i++) {{
            const l = Math.max(-1,Math.min(1,ch0[i])), r = Math.max(-1,Math.min(1,ch1[i]));
            view.setInt16(pos, l<0?l*0x8000:l*0x7fff, true); view.setInt16(pos+2, r<0?r*0x8000:r*0x7fff, true); pos += 4;
          }}
          const bytes = new Uint8Array(wavBuf); let bin = '';
          for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(i, i+0x8000));
          return btoa(bin);
        }}
      }};
      renderFrame(0); updateUI(0); requestAnimationFrame(tick);
    }})();
  </script>
</body>
</html>
"""


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 build_episode.py <episode_config.json> <output.html>")
        sys.exit(1)
    cfg_path = os.path.abspath(sys.argv[1])
    out_path = os.path.abspath(sys.argv[2])
    with open(cfg_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    html = build_html(cfg, os.path.dirname(cfg_path))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"OK: Generated {out_path} ({len(html)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
