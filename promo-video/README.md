# Promo Video (`promo-video/`)

Programmatic **Remotion** motion video (`2560x1440 @ 60fps`, `H.264 MP4`, `--crf=14`) showcasing the full **QA / SDET Remote Job Intelligence Platform**.

## Architecture & Flow
- **Full walkthrough (`JobTrackerShowcase`):** A narrated product demo with the complete seven-stage flow and native-speed screen captures.
- **Highlights cut (`JobTrackerHighlights`):** A 96-second visual reel that keeps the strongest moments from each stage, moves screen captures at `1.35–1.45×`, and uses directional transitions to make the data flow feel continuous.
- **Stage rail (`StageRail.tsx`):** A persistent seven-step progress indicator ties the diagrams and live captures into one story: sources → filter → alert → apply → Jira → atlas → cloud.
- **Motion Diagrams & Outro (`SceneSourceSearch.tsx`, `Scene3Pipeline.tsx`, `Scene7Outro.tsx`):** Visualizes the 20-source scan, 4-stage filter funnel, and CI/CD quality gate (`452` Pytest + `17` Node tests).

## Commands

```bash
cd promo-video
npm install

# Type-check scenes & composition
npm run typecheck

# Interactive Remotion Studio preview
npm run dev

# Fast 720p preview render to promo-video/out/job-tracker-showcase.mp4
npm run render

# Final 1080p or 1440p high-quality render
npm run render:1080p
npm run render:1440p

# 96-second visual highlights cut: 720p preview or 1440p final
npm run render:highlights
npm run render:highlights:1440p
```

## Cross-Machine & Agent Setup Notes
- **Windows PowerShell:** If `.ps1` execution policy blocks `npm`/`npx`, invoke `npm.cmd` and `npx.cmd`.
- **Fresh PC bootstrap:** Install Node.js 22+ LTS (e.g. `winget install OpenJS.NodeJS.LTS`), run `npm install`, then `npm run typecheck` and `npm run render`. Remotion automatically downloads Chromium Headless Shell and FFmpeg on first render.
- **Transferred MP4 / media:** `promo-video/out/` and `*.mp4` are gitignored. Note that `remotion.config.ts` sets `Config.setOverwriteOutput(true)` — if you copied an existing `job-tracker-showcase.mp4` from another PC or want to edit/wrap transferred clips (via `<Video>` / `<Img>` / `<Audio>` in `promo-video/public/`), render to a distinct output filename or back up the transferred `.mp4` first.
