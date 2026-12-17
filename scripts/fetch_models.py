#!/usr/bin/env python3
"""Find and download one prompt-matched CC0 Poly Haven glTF model.

Uses Poly Haven's official keyless semantic search and file API. Only a small
1k glTF asset is downloaded; Blender uses the real model instead of relying
solely on procedural stand-ins. If no suitable model exists, the scene builder
keeps its procedural fallback.
"""
import json
import os
import re
import urllib.parse
import urllib.request

API = "https://api.polyhaven.com"
OUT = "assets/polyhaven/models"
os.makedirs(OUT, exist_ok=True)
prompt = " ".join(os.getenv("PROMPT", "").split())[:100]
if not prompt:
    print("No prompt; skipping model retrieval.")
    raise SystemExit(0)

def get_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": "CineForgeAI/1.0 (Poly Haven integration)"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)

def download(url, path, remaining):
    request = urllib.request.Request(url, headers={"User-Agent": "CineForgeAI/1.0"})
    with urllib.request.urlopen(request, timeout=90) as response:
        size = response.headers.get("Content-Length")
        if size and int(size) > remaining:
            raise RuntimeError("Asset exceeds download budget")
        total = 0
        with open(path, "wb") as output:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > remaining:
                    raise RuntimeError("Asset exceeded download budget")
                output.write(chunk)
    return total

try:
    query = urllib.parse.urlencode({"q": prompt.lower(), "type": "models", "limit": 5})
    results = get_json(API + "/v2/search?" + query).get("data", {}).get("results", [])
    if not results:
        print("Poly Haven has no matching model results; using procedural subject.")
        raise SystemExit(0)
    candidate = results[0]
    score = float(candidate.get("score", 0))
    slug = str(candidate.get("slug", ""))
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,100}", slug) or score < 0.38:
        print("No sufficiently relevant Poly Haven model; using procedural subject. Top score:", score)
        raise SystemExit(0)

    info = get_json(API + "/v2/info/" + urllib.parse.quote(slug, safe=""))
    meta = info.get("data", info)
    file_response = get_json(API + "/v2/files/" + urllib.parse.quote(slug, safe=""))
    files = file_response.get("data", file_response)
    gltf_levels = files.get("gltf", {})
    if not gltf_levels:
        print("Matching Poly Haven model has no glTF format; using procedural subject.")
        raise SystemExit(0)

    resolution = "1k" if "1k" in gltf_levels else sorted(gltf_levels.keys())[0]
    model_entry = gltf_levels[resolution].get("gltf")
    if not isinstance(model_entry, dict) or not model_entry.get("url"):
        print("No downloadable glTF file; using procedural subject.")
        raise SystemExit(0)

    folder = os.path.join(OUT, slug)
    os.makedirs(folder, exist_ok=True)
    total = 0
    model_url = model_entry["url"]
    model_name = os.path.basename(urllib.parse.urlparse(model_url).path)
    model_path = os.path.join(folder, model_name)
    total += download(model_url, model_path, 35 * 1024 * 1024)

    includes = model_entry.get("include", {})
    for relative, item in includes.items():
        # Keep every dependency inside the selected asset folder.
        rel = os.path.normpath(str(relative)).replace("\\", "/")
        if rel.startswith("../") or rel.startswith("/") or rel == "..":
            raise RuntimeError("Unsafe model dependency path")
        target = os.path.join(folder, rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        total += download(item["url"], target, 35 * 1024 * 1024 - total)

    manifest = {
        "provider": "Poly Haven",
        "asset_id": slug,
        "name": meta.get("name", slug),
        "description": meta.get("description", ""),
        "license": "CC0",
        "source": "https://polyhaven.com/a/" + slug,
        "search_query": prompt,
        "semantic_score": score,
        "resolution": resolution,
        "model_file": model_path,
        "bytes_downloaded": total
    }
    with open("assets/polyhaven/model_manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print("Poly Haven model ready:", slug, "| score:", score, "| bytes:", total)
except SystemExit:
    raise
except Exception as exc:
    print("Optional Poly Haven model skipped; procedural subject remains available:", str(exc))
