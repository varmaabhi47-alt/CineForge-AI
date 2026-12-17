#!/usr/bin/env python3
"""Fetch one lightweight CC0 Poly Haven HDRI for cinematic world lighting.

This is an optional enhancement: if the public API or download is unavailable,
the Blender scene continues with its procedural world lighting.
"""
import json
import os
import re
import urllib.request

API = "https://api.polyhaven.com"
OUT = "assets/polyhaven"
os.makedirs(OUT, exist_ok=True)
prompt = os.getenv("PROMPT", "").lower()

def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "CineForgeAI/1.0 (Poly Haven asset integration)"})
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.load(response)

def words(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))

try:
    assets = get_json(API + "/assets?type=hdris")
    prompt_words = words(prompt)
    ranked = []
    for asset_id, meta in assets.items():
        searchable = " ".join([
            asset_id, meta.get("name", ""), meta.get("description", ""),
            " ".join(meta.get("tags", [])), " ".join(meta.get("categories", []))
        ])
        overlap = len(prompt_words & words(searchable))
        # Prefer a broadly useful studio/environment map when the prompt has no match.
        ranked.append((overlap, int(meta.get("download_count", 0)), asset_id, meta))
    ranked.sort(reverse=True)
    if not ranked:
        raise RuntimeError("Poly Haven returned no HDRIs")
    _, _, asset_id, meta = ranked[0]
    files = get_json(API + "/files/" + asset_id)

    candidates = []
    def walk(node, path=""):
        if isinstance(node, dict):
            url = node.get("url")
            if isinstance(url, str) and url.lower().endswith(".hdr"):
                size = int(node.get("size", 10**12))
                candidates.append((size, path, url))
            for key, value in node.items():
                walk(value, path + "/" + str(key))
        elif isinstance(node, list):
            for index, value in enumerate(node):
                walk(value, path + "/" + str(index))
    walk(files)
    candidates = [item for item in candidates if item[0] <= 80 * 1024 * 1024]
    if not candidates:
        raise RuntimeError("No HDRI file under 80 MB was listed")
    size, file_path, url = min(candidates, key=lambda item: item[0])
    target = os.path.join(OUT, asset_id + ".hdr")
    request = urllib.request.Request(url, headers={"User-Agent": "CineForgeAI/1.0"})
    with urllib.request.urlopen(request, timeout=90) as response, open(target, "wb") as output:
        output.write(response.read())
    with open(os.path.join(OUT, "asset_manifest.json"), "w", encoding="utf-8") as f:
        json.dump({
            "provider": "Poly Haven", "asset_id": asset_id,
            "name": meta.get("name", asset_id), "license": "CC0",
            "source": "https://polyhaven.com/a/" + asset_id,
            "file": target, "file_variant": file_path, "bytes": os.path.getsize(target)
        }, f, indent=2)
    print("Poly Haven HDRI ready:", asset_id, "(", os.path.getsize(target), "bytes )")
except Exception as exc:
    print("Poly Haven optional asset skipped; using procedural lighting:", str(exc))
