#!/usr/bin/env python3
"""Mix Kokoro narration, original generated ambience and sidecar-verified licensed layers."""
import json, subprocess
from pathlib import Path
O=Path("output"); A=Path("assets/audio"); A.mkdir(parents=True,exist_ok=True)
plan=json.load(open(O/"scene_plan.json",encoding="utf-8")); dur=float(plan.get("duration",10))
if not (O/"narration.wav").exists():raise SystemExit("Kokoro narration missing")
allow=("CC0","Public Domain","CC BY 3.0","CC BY 4.0")
layers=[]
for p in sorted(A.iterdir()):
 if p.suffix.lower() not in (".wav",".mp3",".ogg",".flac",".m4a"):continue
 side=p.with_suffix(p.suffix+".license.json")
 if not side.exists():print("Sound held: no sidecar",p.name);continue
 try:
  r=json.load(open(side,encoding="utf-8"))
  if r.get("license") not in allow or not all(r.get(k) for k in ("creator","source_url","license_url")):
   print("Sound held: unsupported/incomplete rights",p.name);continue
  layers.append((p,r))
 except Exception as e:print("Sound held:",p.name,e)
amb=O/"original_ambience.wav"
flt="[0:a]volume=0.035,lowpass=f=180[a0];[1:a]volume=0.018,lowpass=f=240[a1];[a0][a1]amix=inputs=2:normalize=0,afade=t=in:st=0:d=1.5,afade=t=out:st="+str(max(0,dur-2))+":d=2[out]"
subprocess.run(["ffmpeg","-y","-f","lavfi","-i",f"sine=frequency=55:sample_rate=48000:duration={dur}",
 "-f","lavfi","-i",f"sine=frequency=82.41:sample_rate=48000:duration={dur}",
 "-filter_complex",flt,"-map","[out]","-c:a","pcm_s16le",str(amb)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
inputs=["-i",str(O/"narration.wav"),"-i",str(amb)]
filters=["[0:a]highpass=f=70,acompressor=threshold=-18dB:ratio=2.5:attack=15:release=180[narr]","[1:a]volume=0.55[amb]"]
labels=["[narr]","[amb]"]; manifest=[]
for i,(p,r) in enumerate(layers,2):
 inputs += ["-i",str(p)]; lab=f"s{i}"
 filters.append(f"[{i}:a]volume=0.22[{lab}]");labels.append(f"[{lab}]")
 manifest.append({"file":str(p),"license":r["license"],"creator":r["creator"],"source_url":r["source_url"],"license_url":r["license_url"],"attribution":r.get("attribution",r["creator"])})
filters.append("".join(labels)+f"amix=inputs={len(labels)}:duration=longest:dropout_transition=2,loudnorm=I=-16:TP=-1.5:LRA=11,alimiter=limit=0.95[out]")
subprocess.run(["ffmpeg","-y",*inputs,"-filter_complex",";".join(filters),"-map","[out]","-t",str(dur),"-ar","48000","-c:a","pcm_s16le",str(O/"sound_mix.wav")],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
json.dump({"narration":"Kokoro","ambience":"original synthesized tones","licensed_layers":manifest,
 "allowlist":list(allow)},open(O/"sound_manifest.json","w"),indent=2)
print("Sound mix ready; licensed layers:",len(layers))
