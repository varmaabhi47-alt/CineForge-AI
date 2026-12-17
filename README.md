# CineForge AI
Phone-first AI-directed Blender documentary animation studio.

## Current production pipeline
- Gemini acts as the AI director when the `GEMINI_API_KEY` Actions secret is configured.
- The director produces a validated multi-shot storyboard: establishing reveal, approach, detail, scale/context and final image.
- Blender builds prompt-aware procedural subjects and environments, with shot-specific camera framing, lighting and motion.
- A deterministic fallback storyboard is used if Gemini is unavailable.
- Preview mode renders at reduced resolution; final mode renders at 1920×1080.
- FFmpeg encodes the numbered Blender frames into an MP4 artifact.

## Setup
1. Add repository secret `GEMINI_API_KEY` under Settings → Secrets and variables → Actions (optional, but required for prompt-specific AI storyboards).
2. Enable GitHub Actions.
3. Enable Pages: Settings → Pages → Deploy from a branch → `main` / `(root)`.
4. Open Actions → CineForge Render → Run workflow. Start with Preview and a short duration.
5. Download the MP4 from the completed run's Artifacts section.

## Cost and limitations
No paid resources or automatic billing are configured. GitHub Actions quotas and free AI API limits apply. Blender renders on a CPU runner; longer 1080p work can be slow or exceed runner limits. The current scene builder uses procedural geometry, not a full photorealistic asset library. A successful workflow and uploaded MP4 are required before a render is considered complete.

## Quality roadmap
- Expand prompt-to-scene understanding and subject-specific modelling.
- Add continuity-aware shot planning and richer camera choreography.
- Add original narration, sound design and music.
- Add automated shot-quality checks and preview-based regeneration.
- Build reusable, openly licensed asset libraries.

## Security
Never commit API keys. Use GitHub Actions secrets. Generated scenes are hypotheses from the director plan and must be reviewed; no external or copyrighted assets are fetched automatically.
