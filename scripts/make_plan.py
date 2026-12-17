import json, os, urllib.request
prompt=os.getenv("PROMPT","A mysterious artifact in a cinematic studio")
duration=int(os.getenv("DURATION","10"))
plan={"title":"CineForge Scene","subject":"a glowing geometric artifact","environment":"dark cinematic studio","mood":"dramatic and atmospheric","colors":["midnight blue","warm gold"],"camera":"slow_orbit","motion":"float","lighting":"volumetric","duration":duration,"prompt":prompt}
key=os.getenv("GEMINI_API_KEY")
if key:
    instruction=f"""Act as a cinematic 3D art director. Return ONLY JSON with keys title, subject, environment, mood, colors (2 color names), camera (slow_orbit, push_in, pull_back), motion (float, rotate, pulse), lighting (volumetric, studio, sunset). Be visually concrete and feasible for a procedural Blender scene. No external assets or copyrighted characters. Request: {prompt}"""
    payload=json.dumps({"contents":[{"parts":[{"text":instruction}]}],"generationConfig":{"responseMimeType":"application/json","temperature":0.7}}).encode()
    req=urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent",data=payload,headers={"Content-Type":"application/json","x-goog-api-key":key})
    try:
        with urllib.request.urlopen(req,timeout=45) as r: data=json.load(r)
        ai=json.loads(data["candidates"][0]["content"]["parts"][0]["text"])
        plan.update(ai)
    except Exception as e: print("AI planner unavailable; using safe fallback:",e)
plan["duration"]=duration; plan["prompt"]=prompt
os.makedirs("output",exist_ok=True)
json.dump(plan,open("output/scene_plan.json","w"),indent=2)
print(json.dumps(plan,indent=2))
