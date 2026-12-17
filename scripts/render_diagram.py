#!/usr/bin/env python3
"""Render optional scientific process diagrams with Manim Community.

The storyboard remains the source of truth. Manim is invoked only when the
director supplies a validated diagram object; ordinary films incur no install
or render cost. The black background is screen-blended by HyperFrames.
"""
import json, os, subprocess, sys
from pathlib import Path

with open("output/scene_plan.json", encoding="utf-8") as f:
    plan = json.load(f)
diagram = plan.get("diagram")
if not isinstance(diagram, dict):
    print("No specialist diagram in storyboard; skipping Manim.")
    raise SystemExit(0)

title = str(diagram.get("title", "The process"))[:70]
nodes = [str(x)[:42] for x in diagram.get("nodes", [])[:4] if str(x).strip()]
if len(nodes) < 2:
    print("Diagram needs at least two nodes; skipping Manim.")
    raise SystemExit(0)
start = max(0.0, min(float(diagram.get("start_seconds", 3)), float(plan.get("duration", 10)) - 1))
length = max(2.0, min(float(diagram.get("duration_seconds", 5)), float(plan.get("duration", 10)) - start))
out = Path("output/manim_media")
out.mkdir(parents=True, exist_ok=True)
source = Path("output/manim_diagram.py")

# JSON string literals are valid Python string literals for this data.
source.write_text(f"""
from manim import *
config.pixel_width = 1280
config.pixel_height = 720
config.frame_rate = 24
config.background_color = BLACK
TITLE = {json.dumps(title)}
NODES = {json.dumps(nodes)}
DURATION = {length!r}
class DiagramScene(Scene):
    def construct(self):
        heading = Text(TITLE, font_size=42, color=WHITE, weight=BOLD)
        heading.to_edge(UP, buff=1.0)
        self.play(FadeIn(heading, shift=DOWN * 0.15), run_time=0.55)
        count = len(NODES)
        gap = 0.22
        box_w = min(3.0, (config.frame_width - 1.5 - gap * (count - 1)) / count)
        group = VGroup()
        cards = []
        for i, label in enumerate(NODES):
            rect = RoundedRectangle(corner_radius=0.16, width=box_w, height=1.55,
                stroke_color=TEAL if i % 2 == 0 else GOLD, stroke_width=3,
                fill_color=BLUE_E, fill_opacity=0.24)
            text = Text(label, font_size=25, color=WHITE)
            if text.width > box_w - 0.32:
                text.scale_to_fit_width(box_w - 0.32)
            card = VGroup(rect, text)
            cards.append(card)
        row = VGroup(*cards).arrange(RIGHT, buff=gap).move_to(ORIGIN)
        for i, card in enumerate(cards):
            self.play(FadeIn(card, shift=UP * 0.12), run_time=0.42)
            if i:
                arrow = Arrow(cards[i-1].get_right(), card.get_left(),
                    buff=0.08, stroke_width=4, max_tip_length_to_length_ratio=0.22,
                    color=GOLD)
                self.play(Create(arrow), run_time=0.24)
        used = 0.55 + len(cards) * 0.42 + (len(cards)-1) * 0.24
        self.wait(max(0.1, DURATION - used))
""", encoding="utf-8")

cmd = [sys.executable, "-m", "manim", "--disable_caching", "--media_dir", str(out),
       "-o", "diagram", str(source), "DiagramScene"]
print("Rendering specialist diagram with Manim Community:", " → ".join(nodes))
subprocess.run(cmd, check=True)
matches = list(out.rglob("diagram.mp4"))
if not matches:
    matches = list(out.rglob("DiagramScene.mp4"))
if not matches:
    raise RuntimeError("Manim completed without producing the expected MP4")
Path("output/diagram.mp4").write_bytes(matches[0].read_bytes())
with open("output/diagram_manifest.json", "w", encoding="utf-8") as f:
    json.dump({"engine":"Manim Community","license":"MIT","title":title,
               "nodes":nodes,"start_seconds":start,"duration_seconds":length,
               "source":"output/manim_diagram.py"}, f, indent=2)
print("Manim diagram ready:", matches[0])
