# Promo Video (`promo-video/`)

Programmatic **Remotion** motion video (`2560x1440 @ 30fps`, `H.264 MP4`, `--crf=14`) showcasing the full **QA / SDET Remote Job Intelligence Platform**.

## Architecture & Flow
- **Chalkboard Intro & Chapter Highlights:** Draws the full 7-module workflow on a chalkboard (`Scene0Chalkboard.tsx`), then highlights the active module before each chapter.
- **Full-Detail 1x Real Captures (`SceneFullVideo.tsx`):** Plays optional local OBS recordings in `promo-video/public/private/` (gitignored) at native `1x` speed in `2560x1440`, followed by motion animations where applicable.
- **Separate 2K Showcase Scenes:** `SceneSourceSearch.tsx`, `Scene3Pipeline.tsx`, `SceneTelegramCards.tsx`, `Scene5Extension.tsx`, `SceneAtlas2K.tsx`, and `Scene7Outro.tsx`.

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
```

## Cross-Machine & Agent Setup Notes
- **Windows PowerShell:** If `.ps1` execution policy blocks `npm`/`npx`, invoke `npm.cmd` and `npx.cmd`.
- **Fresh PC bootstrap:** Install Node.js 22+ LTS (e.g. `winget install OpenJS.NodeJS.LTS`), run `npm install`, then `npm run typecheck` and `npm run render`. Remotion automatically downloads Chromium Headless Shell and FFmpeg on first render.
- **Transferred MP4 / media:** `promo-video/out/` and `*.mp4` are gitignored. Note that `remotion.config.ts` sets `Config.setOverwriteOutput(true)` — if you copied an existing `job-tracker-showcase.mp4` from another PC or want to edit/wrap transferred clips (via `<Video>` / `<Img>` / `<Audio>` in `promo-video/public/`), render to a distinct output filename or back up the transferred `.mp4` first.
