import json, os, urllib.request

PROMPT = os.getenv("PROMPT", "A mysterious artifact discovered in a forgotten place")
DURATION = max(5, min(30, int(os.getenv("DURATION", "10"))))
TOPIC = " ".join(PROMPT.split()[:7]).strip(" .") or "an extraordinary discovery"

def fallback_narration():
    target_words = max(10, int(DURATION * 2.0))
    beats = [
        f"Today, we explore {TOPIC}.",
        "What begins as a mystery reveals a story shaped by hidden details and surprising scale.",
        "As we move closer, each feature offers a new clue about how this world works.",
        "The wider view reveals connections that are impossible to see from a distance.",
        "And by the end, the discovery is no longer just an image. It is a story we can begin to understand."
    ]
    result = []
    for beat in beats:
        if len(" ".join(result).split()) >= target_words:
            break
        result.append(beat)
    return " ".join(result)

FALLBACK = {
    "title": TOPIC.title()[:70],
    "logline": "A cinematic documentary-style visual journey from mystery to revelation.",
    "visual_style": "grounded cinematic 3D documentary",
    "narration": fallback_narration(),
    "diagram": None,
    "palette": ["deep teal", "warm amber", "charcoal"],
    "shots": [
        {"name":"Establishing reveal","visual":"A vast atmospheric environment establishes scale and mystery around the subject.","action":"Slow atmospheric movement reveals the location.","camera":"wide push-in","environment":"layered distant silhouettes, atmospheric haze and a detailed ground plane","lighting":"cool dawn light with a warm horizon rim"},
        {"name":"Approach","visual":"The camera moves closer and reveals the subject's defining structure.","action":"Subtle environmental motion and drifting dust.","camera":"low tracking shot","environment":"foreground framing elements and midground structures","lighting":"directional side light with soft fill"},
        {"name":"Detail","visual":"A close study of an important surface, mechanism or identifying feature.","action":"A controlled mechanical or organic movement gives the detail life.","camera":"macro close-up","environment":"dark, uncluttered detail stage with practical highlights","lighting":"tight highlights and deep shadows"},
        {"name":"Scale","visual":"The subject is shown in context against surrounding structures or terrain.","action":"A measured orbit exposes depth and scale.","camera":"three-quarter orbit","environment":"layered architecture or terrain with strong depth cues","lighting":"dramatic backlight and atmospheric separation"},
        {"name":"Final image","visual":"A memorable final composition resolves the visual story.","action":"The camera settles as the scene holds for a beat.","camera":"heroic wide pull-back","environment":"clean silhouette, layered background and restrained particles","lighting":"balanced cinematic key, rim and ambient fill"}
    ]
}

def clean_plan(raw):
    if not isinstance(raw, dict): raise ValueError("plan must be an object")
    shots = raw.get("shots")
    if not isinstance(shots, list) or len(shots) < 4: raise ValueError("at least four shots required")
    clean = []
    for i, shot in enumerate(shots[:6]):
        if not isinstance(shot, dict): continue
        clean.append({
            "name": str(shot.get("name", f"Shot {i+1}"))[:80],
            "visual": str(shot.get("visual", ""))[:500],
            "action": str(shot.get("action", ""))[:300],
            "camera": str(shot.get("camera", "slow push-in"))[:100],
            "environment": str(shot.get("environment", ""))[:400],
            "lighting": str(shot.get("lighting", "cinematic soft light"))[:200]
        })
    if len(clean) < 4: raise ValueError("not enough valid shots")
    diagram = raw.get("diagram")
    clean_diagram = None
    if isinstance(diagram, dict):
        nodes = [str(x)[:42] for x in diagram.get("nodes", [])[:4] if str(x).strip()]
        if len(nodes) >= 2:
            clean_diagram = {
                "title": str(diagram.get("title", "The process"))[:70],
                "nodes": nodes,
                "start_seconds": max(0, min(float(diagram.get("start_seconds", 3)), DURATION - 2)),
                "duration_seconds": max(2, min(float(diagram.get("duration_seconds", 5)), DURATION - max(0, min(float(diagram.get("start_seconds", 3)), DURATION - 2))))
            }
    return {
        "title": str(raw.get("title", "CineForge Film"))[:100],
        "logline": str(raw.get("logline", ""))[:300],
        "visual_style": str(raw.get("visual_style", "cinematic documentary"))[:160],
        "narration": str(raw.get("narration", FALLBACK["narration"]))[:4000],
        "diagram": clean_diagram,
        "palette": [str(x)[:40] for x in raw.get("palette", FALLBACK["palette"])[:4]],
        "shots": clean,
        "duration": DURATION,
        "prompt": PROMPT
    }

plan = None
key = os.getenv("GEMINI_API_KEY")
if key:
    schema = {
        "title":"short film title",
        "logline":"one sentence documentary premise",
        "visual_style":"coherent visual direction",
        "narration":"spoken documentary narration, paced for the requested duration, vivid but factual, no stage directions",
        "diagram": {"title":"short process title","nodes":["first stage","second stage","third stage"],"start_seconds":3,"duration_seconds":5},
        "palette":["three color names"],
        "shots":[
            {"name":"shot title","visual":"specific visible composition","action":"what moves","camera":"camera framing and movement","environment":"specific 3D environment details","lighting":"specific light design"}
        ]
    }
    instruction = (
        "You are an award-winning documentary film director and 3D production designer. "
        "Turn the user's idea into 5 visually distinct, production-ready Blender shots. "
        "Create a beginning, reveal, detail, scale/context and memorable ending. "
        "Every shot must describe concrete visible objects, foreground/midground/background layers, "
        "a distinct camera setup, a clear action and lighting. Avoid generic glowing spheres, orbit rings, "
        "empty studios, abstract filler, title cards and vague adjectives. Be faithful to the subject. "
        "Keep designs feasible with available open-source assets and Blender. " 
        "Write concise, compelling spoken narration for the exact requested duration, around 2.1 words per second. " 
        "Use varied sentence lengths, natural spoken phrasing, a strong hook and a memorable final line. "
        "Include a diagram only when a scientific mechanism, sequence or causal process genuinely benefits from a clear visual explanation; otherwise set diagram to null. Use 2-4 short node labels and place it during a relevant shot. "
        "Return ONLY valid JSON matching this example structure: " + json.dumps(schema) +
        "\nUser's film idea: " + PROMPT
    )
    payload = json.dumps({"contents":[{"parts":[{"text":instruction}]}],
                          "generationConfig":{"responseMimeType":"application/json","temperature":0.8}}).encode()
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent",
        data=payload, headers={"Content-Type":"application/json","x-goog-api-key":key})
    try:
        with urllib.request.urlopen(req, timeout=50) as response:
            data = json.load(response)
        candidate = data["candidates"][0]["content"]["parts"][0]["text"]
        plan = clean_plan(json.loads(candidate))
        print("Director: Gemini produced a validated multi-shot storyboard.")
    except Exception as exc:
        print("Director fallback activated:", str(exc))

if plan is None:
    plan = clean_plan(FALLBACK)

os.makedirs("output", exist_ok=True)
with open("output/scene_plan.json", "w", encoding="utf-8") as f:
    json.dump(plan, f, indent=2)
print(json.dumps(plan, indent=2))
