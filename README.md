# CineForge AI
Phone-first AI-directed Blender documentary animation studio.

## Integrated production stack

CineForge keeps its existing GitHub Actions + Blender + FFmpeg workflow and selectively reuses proven open-source components and patterns:

- **OpenMontage-inspired stage pipeline:** director plan → assets → Blender shots → FFmpeg composition → output checks. We reuse the practical stage separation and validation ideas, not the entire OpenMontage application.
- **Smashcut-inspired staged rendering:** quick preview/look-development before the expensive final render. Existing Preview and Final modes remain the user-facing controls.
- **Poly Haven assets:** the render workflow optionally fetches one prompt-relevant, lightweight CC0 HDRI through the official public API and loads it into Blender for natural environment lighting. If the API/download fails, rendering falls back to the procedural world. CineForge credits the live API with a “Powered by Poly Haven” note in the studio.
- **Blender + FFmpeg:** retained as the core rendering and encoding tools.

## Setup

1. Add repository secret `GEMINI_API_KEY` under Settings → Secrets and variables → Actions (optional; without it, the deterministic fallback storyboard is used).
2. Enable GitHub Actions.
3. Enable Pages: Settings → Pages → Deploy from a branch → `main` / `(root)`.
4. Open Actions → CineForge Render → Run workflow. Start with Preview and a short duration.
5. Download the MP4 from the completed run's Artifacts section.

## Cost and limitations

No paid resources, paid API providers, GPU rentals, or automatic billing are configured. Poly Haven's public API and CC0 assets are free; its API terms require a clear attribution/credit when using the live API. GitHub Actions quotas and free AI API limits apply. Blender renders on a CPU runner; longer 1080p work can be slow or exceed runner limits. The current builder still uses some procedural geometry and does not yet provide a photorealistic asset for every subject. A successful workflow and uploaded MP4 are required before a render is considered complete.

## Integration choices

- We are **not** copying or installing the full OpenMontage stack: it is a much larger agent-first application and is licensed AGPL-3.0. CineForge borrows its stage/checkpoint/quality-gate approach while retaining its small GitHub Actions deployment.
- We are **not** installing Smashcut as a second video editor. Its staged preview/final workflow and code-driven editing concepts inform CineForge's existing Blender/FFmpeg pipeline.
- Blender AI Bridge is not installed because it expects a live Blender connection; CineForge runs headless Blender in GitHub Actions.
- Kokoro TTS is a promising Apache-2.0 voice model, but it is not yet enabled in the render workflow. Its Python/PyTorch/model downloads need a measured CPU-runner test before it becomes a default dependency; we will not add a huge dependency blindly.

## Security and provenance

Never commit API keys. Use GitHub Actions secrets. Generated scenes are hypotheses from the director plan and must be reviewed. Downloaded environment assets are recorded in `assets/polyhaven/asset_manifest.json` with provider, asset ID, source URL and CC0 license. No external or copyrighted assets are fetched automatically.
