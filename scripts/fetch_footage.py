#!/usr/bin/env python3
"""Rights-gated NASA, Wikimedia Commons and Prelinger footage intake. Fail closed."""
import json, os, re, urllib.parse, urllib.request
from pathlib import Path
P=os.getenv("PROMPT","documentary").strip()
O=Path("assets/footage"); O.mkdir(parents=True,exist_ok=True)
Path("output").mkdir(parents=True,exist_ok=True)
MAX=180*1024*1024
H={"User-Agent":"CineForgeAI/1.0 rights-aware media research"}
def get(u):
 r=urllib.request.Request(u,headers=H)
 with urllib.request.urlopen(r,timeout=35) as x:return json.load(x)
def dl(u,p):
 r=urllib.request.Request(u,headers=H); n=0
 with urllib.request.urlopen(r,timeout=120) as x,open(p,"wb") as f:
  while True:
   b=x.read(1024*1024)
   if not b:break
   n+=len(b)
   if n>MAX:raise ValueError("asset exceeds size cap")
   f.write(b)
 if n<4096:raise ValueError("asset too small")
 return n
def slug(s):return re.sub(r"[^a-zA-Z0-9_-]+","_",str(s))[:65] or "clip"
items=[]
def add(source,title,page,license,license_url,creator,attribution,status,path=None,note=""):
 items.append(dict(source=source,title=title,source_url=page,license=license,license_url=license_url,
 creator=creator,attribution=attribution,status=status,local_file=path,note=note))
# NASA: only download when item metadata itself explicitly says public domain.
try:
 q=urllib.parse.urlencode({"q":P,"media_type":"video","page_size":5})
 for it in get("https://images-api.nasa.gov/search?"+q).get("collection",{}).get("items",[])[:5]:
  if any(x.get("status")=="approved" for x in items): break
  d=(it.get("data") or [{}])[0]; nid=d.get("nasa_id",""); title=d.get("title","NASA clip")
  try:
   loc=get("https://images-api.nasa.gov/metadata/"+urllib.parse.quote(nid)).get("location")
   md=get(loc) if loc else {}
  except Exception:md={}
  rights=" ".join(str(md.get(k,"")) for k in ("rights","license","copyright","usage"))
  low=rights.lower(); desc=str(d.get("description","")).lower()
  pd=("public domain" in low or "public-domain" in low or "not subject to copyright" in low)
  third=any(w in (desc+" "+low) for w in ("copyrighted","licensed music","all rights reserved","third-party"))
  if not pd or third:
   add("NASA",title,it.get("href",""),"unverified","","","NASA attribution required","manual_review",
       note="Item-level rights not explicit or third-party content indicated; deliberately not downloaded.")
   continue
  urls=get("https://images-api.nasa.gov/asset/"+urllib.parse.quote(nid))
  vids=[u for u in urls if re.search(r"\.(mp4|mov|webm)$",u,re.I)]
  if not vids:continue
  p=O/(slug(nid)+".mp4"); n=dl(vids[0],p)
  add("NASA",title,it.get("href",""),"Public domain (item metadata)","","NASA","NASA; creator where listed","approved",str(p),f"{n} bytes; inspect people, trademarks and embedded audio before release.")
except Exception as e:print("NASA source skipped:",e)
# Commons: accept only clear PD/CC0/CC BY; preserve creator and licence link.
try:
 params={"action":"query","generator":"search","gsrsearch":"filetype:video "+P,"gsrnamespace":"6","gsrlimit":"6","prop":"imageinfo","iiprop":"url|extmetadata","format":"json"}
 for page in get("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(params)).get("query",{}).get("pages",{}).values():
  if any(x.get("status")=="approved" for x in items): break
  info=(page.get("imageinfo") or [{}])[0]; m=info.get("extmetadata") or {}
  def val(k):return re.sub("<[^>]+>","",str((m.get(k) or {}).get("value",""))).strip()
  lic,lu,artist=val("LicenseShortName"),val("LicenseUrl"),val("Artist")
  ll=lic.lower()
  ok=("cc0" in ll or "public domain" in ll or ll in ("cc by 4.0","cc by 3.0","cc by 2.0","cc by 1.0"))
  u=info.get("url",""); title=page.get("title","Commons clip")
  if not ok or not artist or not lu or not u.lower().split("?")[0].endswith((".mp4",".webm",".ogv")):
   add("Wikimedia Commons",title,info.get("descriptionurl",""),lic or "unverified",lu,artist,artist,"manual_review",
       note="Missing creator/licence metadata or licence outside automatic allowlist; not downloaded.")
   continue
  ext=Path(urllib.parse.urlparse(u).path).suffix.lower(); p=O/(slug(page.get("pageid",title))+ext)
  n=dl(u,p)
  add("Wikimedia Commons",title,info.get("descriptionurl",""),lic,lu,artist,artist+"; "+lic+"; "+lu,"approved",str(p),f"{n} bytes.")
except Exception as e:print("Wikimedia source skipped:",e)
# Internet Archive: Prelinger collection only; item metadata must explicitly say PD or CC0.
try:
 q=urllib.parse.urlencode({"q":'collection:prelinger AND mediatype:movies AND '+P,"fl[]":["identifier","title"],"rows":4,"output":"json"},doseq=True)
 for doc in get("https://archive.org/advancedsearch.php?"+q).get("response",{}).get("docs",[]):
  if any(x.get("status")=="approved" for x in items): break
  ident=doc.get("identifier",""); md=get("https://archive.org/metadata/"+urllib.parse.quote(ident)); m=md.get("metadata",{})
  lu=str(m.get("licenseurl","")); lic=str(m.get("license","")); low=(lu+" "+lic).lower()
  if not any(x in low for x in ("publicdomain","public-domain","creativecommons.org/publicdomain/zero")):
   add("Internet Archive / Prelinger",m.get("title",ident),"https://archive.org/details/"+ident,lic or "unverified",lu,
       m.get("creator",""),"Prelinger Archives / Internet Archive","manual_review",
       note="No item-level PD/CC0 metadata; not downloaded.")
   continue
  fs=[f for f in md.get("files",[]) if f.get("name","").lower().endswith(".mp4") and int(f.get("size",0) or 0)<=MAX]
  if not fs:continue
  f=sorted(fs,key=lambda z:int(z.get("size",0) or 0))[0]
  u="https://archive.org/download/"+urllib.parse.quote(ident)+"/"+urllib.parse.quote(f["name"],safe="/")
  p=O/(slug(ident)+".mp4"); n=dl(u,p)
  add("Internet Archive / Prelinger",m.get("title",ident),"https://archive.org/details/"+ident,lic or "Public Domain",lu,
      m.get("creator",""),"Archival footage supplied by Internet Archive (at archive.org) in association with Prelinger Archives",
      "approved",str(p),f"{n} bytes.")
except Exception as e:print("Internet Archive source skipped:",e)
json.dump({"policy":"fail closed; manual-review items are never downloaded","assets":items},
 open("output/footage_manifest.json","w",encoding="utf-8"),indent=2)
print("Footage intake:",sum(x["status"]=="approved" for x in items),"downloaded;",sum(x["status"]=="manual_review" for x in items),"held.")
