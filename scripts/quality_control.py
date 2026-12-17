#!/usr/bin/env python3
"""Automated render gate: stream integrity, duration, decode and sampled-frame motion diagnostics."""
import csv,json,subprocess,sys
import cv2,numpy as np
from scenedetect import detect,ContentDetector
V="output/cineforge-final.mp4"; plan=json.load(open("output/scene_plan.json",encoding="utf-8"))
expected=float(plan.get("duration",0)); report={"checks":[],"warnings":[],"failed":[]}
def check(n,ok,d):
 report["checks"].append({"name":n,"passed":bool(ok),"detail":d})
 if not ok:report["failed"].append(n)
p=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",V],text=True))
s=p.get("streams",[]);v=[x for x in s if x.get("codec_type")=="video"];a=[x for x in s if x.get("codec_type")=="audio"]
actual=float(p.get("format",{}).get("duration",0))
check("video_stream",bool(v),"video stream present");check("audio_stream",bool(a),"audio stream present")
check("duration",expected*.90<=actual<=expected*1.15,f"expected {expected:.2f}s, actual {actual:.2f}s")
if v:check("resolution",int(v[0].get("width",0))>=640 and int(v[0].get("height",0))>=360,f"{v[0].get('width')}x{v[0].get('height')}")
dec=subprocess.run(["ffmpeg","-v","error","-i",V,"-f","null","-"],capture_output=True,text=True)
check("full_decode",dec.returncode==0,(dec.stderr or "decode succeeded")[-500:])
scenes=detect(V,ContentDetector(threshold=27,min_scene_len=12))
report["detected_scenes"]=len(scenes);report["planned_shots"]=len(plan.get("shots",[]))
cap=cv2.VideoCapture(V);prev=None;diff=[];samples=[]
for sec in np.arange(0,max(actual,.1),.5):
 cap.set(cv2.CAP_PROP_POS_MSEC,float(sec*1000));ok,frame=cap.read()
 if not ok:continue
 g=cv2.cvtColor(cv2.resize(frame,(160,90)),cv2.COLOR_BGR2GRAY);samples.append((sec,g))
 if prev is not None:diff.append(float(np.mean(cv2.absdiff(prev,g))))
 prev=g
cap.release()
static=sum(x<.65 for x in diff)/len(diff) if diff else 1.0
report["sampled_frames"]=len(samples);report["near_static_interval_ratio"]=round(static,3)
check("not_frozen",static<.92,f"{static:.1%} of sampled half-second intervals are near-static")
if len(scenes)<max(1,len(plan.get("shots",[]))//3):
 report["warnings"].append("Fewer detected cuts than planned; continuous camera motion may hide edits. Inspect the contact sheet.")
if diff and sum(x<.65 for x in diff)/len(diff)>.75:
 report["warnings"].append("Potentially repetitive/static passage; inspect sampled frames.")
if a:
 ast=subprocess.run(["ffmpeg","-hide_banner","-i",V,"-vn","-af","astats=metadata=1:reset=0","-f","null","-"],capture_output=True,text=True)
 peaks=[x.strip() for x in ast.stderr.splitlines() if "Peak level dB" in x]
 report["audio_peak"]=peaks[-1] if peaks else "not reported"
with open("output/scene_qc.csv","w",newline="") as f:
 w=csv.writer(f);w.writerow(["scene","start_seconds","end_seconds"])
 for i,(st,en) in enumerate(scenes,1):w.writerow([i,st.get_seconds(),en.get_seconds()])
report["status"]="rejected" if report["failed"] else ("passed_with_warnings" if report["warnings"] else "passed")
json.dump(report,open("output/quality_report.json","w"),indent=2);print(json.dumps(report,indent=2))
if report["failed"]:sys.exit("Final render rejected by automated quality gate.")
