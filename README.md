# CineForge AI

Phone-first documentary video production, orchestrated on free GitHub Actions runners. The pipeline connects specialist open-source tools instead of attempting to build a renderer, voice model, editor and vision system from scratch.

## Production pipeline

1. **Director / storyboard** — Gemini when configured, otherwise the deterministic fallback in `scripts/make_plan.py`.
2. **Footage research and rights gate** — `scripts/fetch_footage.py` searches NASA Image and Video Library, Wikimedia Commons and the Prelinger collection in Internet Archive.
3. **3D production** — Blender renders the designed shots; Poly Haven supplies optional CC0 HDRIs and prompt-matched 3D assets.
4. **Narration and sound** — Kokoro ONNX creates narration. `scripts/sound_design.py` adds original synthesized ambience and optional audio files with a complete adjacent licence sidecar.
5. **Editorial composition** — HyperFrames combines the Blender master, approved documentary insert (when one passes the rights gate), Manim diagram, titles, chapters and mixed soundtrack. FFmpeg is the logged fallback.
6. **Automated QC** — PySceneDetect and OpenCV inspect scene changes and sampled-frame motion; ffprobe and FFmpeg check stream presence, duration, resolution and full decode. The final gate rejects technical failures and writes a machine-readable report.

## Footage rights policy (fail closed)

- **NASA:** the general NASA media policy is not proof that every item is clear. CineForge downloads only when the individual item's metadata explicitly identifies public-domain status and no third-party/copyrighted-content warning is found. Otherwise it records the candidate for manual review and does not download it. Inspect identifiable people, logos, embedded music and third-party elements before publication.
- **Wikimedia Commons:** only files with clear creator, licence URL and an allowlisted licence (public domain, CC0 or CC BY) are downloaded automatically. CC BY attribution is recorded. Other licences or incomplete metadata are held for review.
- **Internet Archive:** search is limited to the Prelinger collection. Download requires item-level public-domain or CC0 metadata; the general Archive catalogue is not treated as reusable by default.
- Each candidate is recorded in `output/footage_manifest.json` with source, licence, creator, attribution, local path and review status. Only `approved` records are eligible for the edit. This is an automated screening gate, not a legal opinion; final editorial review remains necessary.

Official guidance: [NASA media usage guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/), [Wikimedia Commons reuse guide](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia/en), [Prelinger Archive rights](https://archivesupport.zendesk.com/hc/en-us/articles/360004715031-Prelinger-Archive).

## Sound rights and mixing

Kokoro narration is mixed with an original synthesized ambience bed. Optional sound effects/music may be placed in `assets/audio/` with a matching `.license.json` sidecar containing `license`, `creator`, `source_url` and `license_url`. The automatic allowlist is CC0, Public Domain, CC BY 3.0 and CC BY 4.0. Files without complete sidecars or with NC/ND/unknown terms are excluded. The sidecar is a provenance declaration supplied with the asset; it is not independent proof of ownership, so check the original asset page before adding it.

The mix is created by FFmpeg with dialogue compression, background ambience, loudness normalization and peak limiting. Output and layer provenance are saved in `output/sound_manifest.json`.

## Automated quality gate

- PySceneDetect records detected cuts and scene timings in `output/scene_qc.csv`.
- OpenCV samples frames and calculates a near-static interval ratio to flag frozen or suspiciously repetitive sequences.
- ffprobe checks audio/video streams, resolution and duration.
- FFmpeg fully decodes the final MP4; decode errors reject the render.
- The machine-readable result is `output/quality_report.json`. Fewer detected cuts are a warning rather than an automatic failure because continuous camera moves can be a deliberate editorial choice.
- RAFT is intentionally not installed by default: it adds a large model/runtime burden and requires a selected checkpoint. It can be added later as an opt-in deeper motion diagnostic.

Automated checks detect technical defects and suspicious motion patterns; they do not certify that a shot is beautiful, factually accurate or artistically convincing. A human review of the final MP4 remains important.

## Run

1. Add `GEMINI_API_KEY` as a GitHub Actions secret if desired. Without it, the deterministic storyboard fallback is used.
2. Open GitHub → Actions → **CineForge Render** → **Run workflow**.
3. Start with **Preview** and a short duration, then inspect the output artifact and QC report.
4. For final output, run **Final** after reviewing the preview.

## Cost and limits

No paid APIs, GPU rentals, paid servers or automatic billing are configured. The workflow uses free GitHub-hosted CPU runners and public APIs. API availability and GitHub Actions usage limits still apply. Blender final rendering can be slow on CPU. Kokoro model files are downloaded during a run. Optional audio is supplied by the user with rights metadata; no paid music subscription is required.

## Main components

- Blender — 3D scene construction and rendering.
- Poly Haven — CC0 models and HDRIs.
- NASA Image and Video Library / Wikimedia Commons / Prelinger — documentary footage candidates subject to the rights gate.
- Kokoro ONNX — narration.
- Manim Community — optional scientific diagrams.
- HyperFrames — editorial composition and motion graphics.
- FFmpeg / ffprobe — audio mixing, encoding and media validation.
- PySceneDetect / OpenCV — shot and motion diagnostics.

No API keys should be committed to the repository. Use GitHub Actions secrets.
