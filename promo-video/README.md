# Promo Video (`promo-video/`)

Programmatic **Remotion** motion video (`1920x1080 @ 30fps`, `H.264 MP4`) showcasing the full **QA / SDET Remote Job Intelligence Platform**.

## Scenes Included (`55.5s` total)
1. **Chalkboard Full Workflow** — Animated chalk diagram drawing all 7 components end-to-end on a dark slate chalkboard.
2. **Live Multi-Source Search & Tracking** — Real page screenshots for 12 public job boards/ATS portals + 8 live API/RSS scanners with an active search spotlight (`LinkedIn` runs last).
3. **4-Stage Quality & Geo Funnel** — Live packet simulation through Title Guard, Geo/Workplace, Language/Stop-Patterns, and SQLite idempotency (`jobs_seen.db`).
4. **Telegram Alert Cards** — Formatted HTML cards with provider badges, extracted salary/B2B day rates, and safe delivery guarantees.
5. **Manifest V3 Chrome Extension** — Gemini-backed screening answer drafting, deterministic portfolio links, and frame-aware contact autofill (never auto-submits).
6. **Gmail → Jira Sync & 3D QA Skills Atlas** — Read-only OAuth classification with PDF evidence + interactive 3D requirement graph (`80 vacancies · 242 requirements`).
7. **CI/CD & Quality Gate** — `tracker_cron.yml` 24/7 cloud execution and `tests.yml` (`451` pytest + Chrome extension Node tests).

## Commands

```bash
cd promo-video
npm install

# Type-check scenes & composition
npm run typecheck

# Interactive Remotion Studio preview
npm run dev

# Render 1080p MP4 to promo-video/out/job-tracker-showcase.mp4
npm run render
```

## Cross-Machine & Agent Setup Notes
- **Windows PowerShell:** If `.ps1` execution policy blocks `npm`/`npx`, invoke `npm.cmd` and `npx.cmd`.
- **Fresh PC bootstrap:** Install Node.js 22+ LTS (e.g. `winget install OpenJS.NodeJS.LTS`), run `npm install`, then `npm run typecheck` and `npm run render`. Remotion automatically downloads Chromium Headless Shell and FFmpeg on first render.
- **Transferred MP4 / media:** `promo-video/out/` and `*.mp4` are gitignored. Note that `remotion.config.ts` sets `Config.setOverwriteOutput(true)` — if you copied an existing `job-tracker-showcase.mp4` from another PC or want to edit/wrap transferred clips (via `<Video>` / `<Img>` / `<Audio>` in `promo-video/public/`), render to a distinct output filename or back up the transferred `.mp4` first.
