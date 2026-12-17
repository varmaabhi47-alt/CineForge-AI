# CineForge AI
Phone-first AI-directed documentary animation studio, orchestrated on GitHub Actions.

## Integration-first production stack

CineForge uses proven open-source projects as its engines. Custom code is limited to adapters that connect them and project-specific planning where no suitable existing tool covers the job.

| Production stage | Integrated project | Role |
|---|---|---|
| AI production workflow | OpenMontage patterns | Stage-based research, script, scene plan, asset selection and quality gates; selected practices are reused without copying its entire agent application. |
| 3D animation | Blender | Subject animation, environments, lighting and camera work. |
| Environment assets | Poly Haven | Official semantic search retrieves a prompt-matched CC0 glTF model plus a relevant CC0 HDRI when available; Blender imports the model and the workflow records provenance. |
| Narration | Kokoro-82M ONNX | Open-weight neural voice synthesis; quantized ONNX model and voice pack are downloaded during the render. |
| Scientific diagrams | Manim Community | Conditional process/mechanism diagrams, rendered only when the director identifies a genuine explanatory need. |\n| Motion graphics and editorial composition | HyperFrames | HTML/CSS/seekable animation composition, chapter overlays, Manim diagram compositing and final MP4 rendering. |
| Encoding and validation | FFmpeg / ffprobe | Media encoding, fallback narration mux, stream inspection and full decode validation. |

## Render workflow

1. Director creates a shot plan and spoken narration (Gemini when its Actions secret is configured; deterministic fallback otherwise).
2. Poly Haven semantic model search and HDRI retrieval are attempted. A network/API failure or weak model match falls back to procedural geometry/world lighting.
3. Blender renders the animation on a GitHub-hosted CPU runner.
4. Kokoro generates narration locally on the runner. If it cannot produce audio, the workflow stops rather than silently shipping a mute video.
5. If a scientific process diagram is useful, Manim Community renders it as a specialist insert; otherwise Manim is not installed.\n6. HyperFrames composes the rendered footage, narration, title, chapter overlays and optional diagram insert. If HyperFrames itself fails, FFmpeg provides a clearly logged narration-only composition fallback.
7. ffprobe checks for an audio stream and FFmpeg decodes the final MP4 before it is uploaded.

## Run

1. Add GEMINI_API_KEY as an Actions secret if desired; the rest of the workflow has no paid API dependency.
2. Enable GitHub Actions and GitHub Pages.
3. Open Actions → CineForge Render → Run workflow. Start with Preview and a short duration.
4. Download cineforge-final.mp4 from the run's Artifacts section.

## Cost and limitations

No paid resources, paid APIs, GPU rentals, or automatic billing are configured. All model downloads are from public repositories/releases and use free GitHub-hosted CPU compute. GitHub Actions usage limits still apply. The Kokoro model and voice pack add a one-time download cost to each uncached runner. HyperFrames renders using headless Chromium and FFmpeg and can increase CPU/time requirements. 1080p Blender renders can be slow on CPU.

A successful workflow and an inspected playable MP4 are required before a render is considered complete. This pipeline now has better narration and editorial composition, but that alone does not guarantee Fern-level visual quality: high-quality subject assets, detailed animation and shot design remain the next major quality bottlenecks.

## Why not install every project?

We select one strong tool per production job and connect them. Installing multiple competing renderers or desktop apps into a headless GitHub Actions workflow adds dependencies without improving the film. OpenMontage is a large agent-first production system with optional paid providers and GPU-local paths; we reuse its stage/quality-gate approach. Smashcut informs staged preview/final rendering. Blender AI Bridge is not installed because it expects a live Blender connection, while this project renders headlessly. Motion Canvas is not installed as a parallel general-purpose motion-graphics renderer because HyperFrames already owns that role; it can be reconsidered if a specific capability gap appears. NASA media is not automatically downloaded into films yet: each asset needs item-level rights, music/audio exclusions and attribution checks before automated use.

## Licenses and provenance

- HyperFrames: Apache-2.0.\n- Manim Community: MIT.
- Kokoro-82M weights: Apache-2.0; ONNX runtime adapter: see its upstream license.
- Poly Haven models and HDRIs: CC0; the source and asset ID are recorded in output/model_manifest.json and the asset manifest when retrieval succeeds.
- Blender and FFmpeg retain their respective upstream licenses.

Review upstream project and model/asset licenses before redistributing a packaged CineForge build or generated assets. Never commit API keys; use GitHub Actions secrets.
