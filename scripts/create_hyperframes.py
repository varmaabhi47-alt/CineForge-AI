#!/usr/bin/env python3
"""Create an editable HyperFrames post-production composition from Blender output."""
import html
import json
import os
import shutil

root = "output/hyperframes"
os.makedirs(root, exist_ok=True)
for source, target in [
    ("output/cineforge-base.mp4", os.path.join(root, "base.mp4")),
    ("output/narration.wav", os.path.join(root, "narration.wav")),
    ("output/sound_mix.wav", os.path.join(root, "sound_mix.wav")),
    ("output/diagram.mp4", os.path.join(root, "diagram.mp4")),
]:
    if not os.path.isfile(source):
        if source.endswith("diagram.mp4"):
            continue
        raise FileNotFoundError(source)
    shutil.copy2(source, target)

with open("output/scene_plan.json", encoding="utf-8") as f:
    plan = json.load(f)
duration = int(plan.get("duration", 10))
title = html.escape(str(plan.get("title", "CineForge Film")))
shots = plan.get("shots", [])
shot_duration = duration / max(1, len(shots))
overlays = []
for i, shot in enumerate(shots):
    start = round(i * shot_duration, 2)
    length = max(1.0, round(min(shot_duration, 3.2), 2))
    label = html.escape(str(shot.get("name", "Scene"))[:70])
    overlays.append(
        f'<div class="chapter clip" data-start="{start}" data-duration="{length}" '
        f'data-track-index="2"><span>CHAPTER {i+1:02d}</span><b>{label}</b></div>'
    )
diagram = plan.get("diagram") or {}
diagram_overlay = ""
if os.path.isfile(os.path.join(root, "diagram.mp4")):
    diagram_start = max(0, float(diagram.get("start_seconds", 3)))
    diagram_length = max(1, float(diagram.get("duration_seconds", 5)))
    diagram_overlay = (
        f'<video class="clip diagram" data-start="{diagram_start}" '
        f'data-duration="{diagram_length}" data-track-index="3" '
        f'src="diagram.mp4" muted playsinline></video>'
    )
# Only assets that passed the rights gate can be placed on the timeline.
footage_overlay = ""
manifest_path = "output/footage_manifest.json"
if os.path.isfile(manifest_path):
    with open(manifest_path, encoding="utf-8") as mf:
        footage_items = json.load(mf).get("assets", [])
    for item in footage_items:
        if item.get("status") != "approved" or not item.get("local_file") or not os.path.isfile(item["local_file"]):
            continue
        footage_dir = os.path.join(root, "footage")
        os.makedirs(footage_dir, exist_ok=True)
        filename = os.path.basename(item["local_file"])
        shutil.copy2(item["local_file"], os.path.join(footage_dir, filename))
        start = round(duration * 0.36, 2)
        length = max(1.0, min(3.5, duration - start))
        footage_overlay = (f'<video class="clip documentary" data-start="{start}" '
            f'data-duration="{length}" data-track-index="4" src="footage/{html.escape(filename)}" muted playsinline></video>')
        print("Approved documentary insert:", item.get("title"), "|", item.get("license"))
        break
chapters = "\n".join(overlays)
page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>
*{{box-sizing:border-box}}html,body{{margin:0;width:100%;height:100%;overflow:hidden;background:#02060b}}
#stage{{position:relative;width:1920px;height:1080px;overflow:hidden;background:#02060b;color:#fff;font-family:Arial,Helvetica,sans-serif}}
video{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}
.shade{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(0,0,0,.58),transparent 78%),linear-gradient(0deg,rgba(0,0,0,.38),transparent 36%);pointer-events:none}}
.brand{{position:absolute;top:62px;left:82px;font-size:22px;letter-spacing:8px;font-weight:700;color:#e9eff5;opacity:.9}}
.title{{position:absolute;left:82px;bottom:150px;max-width:1450px;font-size:82px;line-height:1.04;font-weight:800;letter-spacing:-2px;text-shadow:0 5px 30px #000}}
.rule{{position:absolute;left:82px;bottom:125px;width:170px;height:5px;background:#d7a56b}}
.chapter{{position:absolute;left:82px;bottom:65px;display:flex;align-items:center;gap:22px;font-size:25px;text-shadow:0 2px 15px #000}}
.chapter span{{font-size:15px;letter-spacing:4px;color:#e4b77f;font-weight:700}}
.chapter b{{font-weight:600;letter-spacing:.4px}}\n.diagram{{mix-blend-mode:screen;pointer-events:none}}
</style>
</head>
<body>
<div id="stage" data-composition-id="cineforge-film" data-start="0" data-width="1920" data-height="1080">
<video class="clip" data-start="0" data-duration="{duration}" data-track-index="0" src="base.mp4" muted playsinline></video>
<audio class="clip" data-start="0" data-duration="{duration}" data-track-index="1" src="sound_mix.wav" data-volume="1"></audio>
<div class="shade"></div>\n{diagram_overlay}
{footage_overlay}
<div class="brand">CINEFORGE DOCUMENTARY</div>
<h1 class="title clip" data-start="0.35" data-duration="4.4" data-track-index="2">{title}</h1>
<div class="rule clip" data-start="0.35" data-duration="4.4" data-track-index="2"></div>
{chapters}
</div>
</body>
</html>'''
with open(os.path.join(root, "index.html"), "w", encoding="utf-8") as f:
    f.write(page)
print("HyperFrames composition prepared:", len(shots), "chapter overlays")
