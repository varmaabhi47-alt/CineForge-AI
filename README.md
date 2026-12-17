# CineForge AI
Phone-first AI-directed Blender animation studio.

## First build
- Browser-based prompt interface (GitHub Pages).
- GitHub Actions workflow for on-demand Blender rendering.
- Gemini scene planning when `GEMINI_API_KEY` is configured; deterministic fallback otherwise.
- Preview render before final-quality 1080p render.
- MP4 delivered as a downloadable Actions artifact.

## Setup
1. Add repository secret `GEMINI_API_KEY` under Settings → Secrets and variables → Actions (optional).
2. Enable GitHub Actions.
3. Enable Pages: Settings → Pages → Deploy from a branch → `main` / `/ (root)`.
4. Open Actions → CineForge Render → Run workflow. Enter a prompt and choose preview first.
5. Download the MP4 from the completed run's Artifacts section.

## Cost and limitations
No paid resources or automatic billing are configured. GitHub Actions quotas and free AI API limits apply. Blender renders on a CPU runner; complex 1080p work can be slow or exceed available runner time. A successful workflow and uploaded MP4 are required before a render is considered complete.

## Security
Never commit API keys. Use GitHub Actions secrets. This is an early foundation; richer cinematic shot design, voice, sound design and asset generation are planned follow-ups.
