import React from 'react';
import {Audio, Sequence, staticFile} from 'remotion';
import {linearTiming, TransitionSeries} from '@remotion/transitions';
import {fade} from '@remotion/transitions/fade';
import {Scale1080p} from './components/Scale1080p';
import {Scene0Chalkboard} from './scenes/Scene0Chalkboard';
import {SceneSourceSearch} from './scenes/SceneSourceSearch';
import {Scene3Pipeline} from './scenes/Scene3Pipeline';
import {SceneFullVideo} from './scenes/SceneFullVideo';
import {Scene7Outro} from './scenes/Scene7Outro';
import {FPS, THEME} from './theme';

const SCALE = FPS / 30;
export const TRANSITION_FRAMES = Math.round(12 * SCALE);

// Exact 1x real-time durations at 60fps for OBS recordings, synced 1:1 with voiceover tracks:
// Telegram: 44.95s = 2697f | Chrome Extension: 31.00s = 1860f | Jira: 43.30s = 2598f
// 3D Graph: 45.47s = 2728f | GitHub Actions: 60.72s = 3643f
const DURATIONS = [
  Math.round(452 * SCALE), // 0: Chalkboard full architecture workflow (15.07s, voice 14.66s)
  Math.round(690 * SCALE), // 1: Live 20-source search grid (23.00s, voice 22.58s)
  Math.round(644 * SCALE), // 2: 4-Stage filter funnel (21.47s, voice 21.05s)
  2697,                    // 3: Real Telegram OBS recording @ 1x 60fps (44.95s, voice 44.02s)
  1860,                    // 4: Real Chrome Extension OBS recording @ 1x 60fps (31.00s, voice 30.10s)
  2598,                    // 5: Real Jira OBS recording @ 1x 60fps (43.30s, voice 42.48s)
  2728,                    // 6: Real 3D QA Skills Atlas OBS recording @ 1x 60fps (45.47s, voice 44.78s)
  3643,                    // 7: Real GitHub Actions OBS recording @ 1x 60fps (60.72s, voice 60.05s)
  Math.round(445 * SCALE), // 8: CI/CD & Quality Gate Outro (14.83s, voice 14.35s)
] as const;

const getSceneStartFrame = (sceneIndex: number): number => {
  let frame = 0;
  for (let i = 0; i < sceneIndex; i++) {
    frame += DURATIONS[i] - TRANSITION_FRAMES;
  }
  return frame;
};

const CUE_OFFSET = Math.round(6 * SCALE);

export const VOICEOVER_CUES = [
  {file: 'voice/00-intro.mp3', fromFrame: Math.round(4 * SCALE)},
  {file: 'voice/01-sources.mp3', fromFrame: getSceneStartFrame(1) + CUE_OFFSET},
  {file: 'voice/02-filters.mp3', fromFrame: getSceneStartFrame(2) + CUE_OFFSET},
  {file: 'voice/03-telegram.mp3', fromFrame: getSceneStartFrame(3) + CUE_OFFSET},
  {file: 'voice/04-extension.mp3', fromFrame: getSceneStartFrame(4) + CUE_OFFSET},
  {file: 'voice/05-jira.mp3', fromFrame: getSceneStartFrame(5) + CUE_OFFSET},
  {file: 'voice/06-atlas.mp3', fromFrame: getSceneStartFrame(6) + CUE_OFFSET},
  {file: 'voice/07-github.mp3', fromFrame: getSceneStartFrame(7) + CUE_OFFSET},
  {file: 'voice/08-outro.mp3', fromFrame: getSceneStartFrame(8) + CUE_OFFSET},
] as const;

export const TOTAL_DURATION_FRAMES =
  DURATIONS.reduce((a, b) => a + b, 0) - (DURATIONS.length - 1) * TRANSITION_FRAMES;

export const JobTrackerShowcase: React.FC = () => {
  const t = linearTiming({durationInFrames: TRANSITION_FRAMES});

  return (
    <>
      <TransitionSeries>
        <TransitionSeries.Sequence durationInFrames={DURATIONS[0]}>
          <Scale1080p>
            <Scene0Chalkboard />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[1]}>
          <Scale1080p>
            <SceneSourceSearch />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[2]}>
          <Scale1080p>
            <Scene3Pipeline />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[3]}>
          <SceneFullVideo
            src="private/telegram_2026-12-01 15-38-40.mp4"
            badge="03 // TELEGRAM BOT FEED"
            title="Live Delivered Alerts & Shared Links (Real Recording)"
            accentColor={THEME.mint}
          stage={3}
          />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[4]}>
          <SceneFullVideo
            src="private/chrome-extension_2026-12-01 16-24-46.mp4"
            badge="04 // CHROME EXTENSION (MV3)"
            title="Gemini Cover Letters & Universal Autofill (Real Recording)"
            accentColor={THEME.orange}
          stage={4}
          />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[5]}>
          <SceneFullVideo
            src="private/Jira 2026-12-01 16-01-45.mp4"
            badge="05 // GMAIL → JIRA SYNC"
            title="Automated Jira Project JA & Gmail Proof (Real Recording)"
            accentColor={THEME.blue}
          stage={5}
          />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[6]}>
          <SceneFullVideo
            src="private/Graph_2026-12-01 20-15-07.mp4"
            badge="06 // 3D QA SKILLS ATLAS"
            title="Interactive 3D Requirements Graph & Evidence Trace (Real Recording)"
            accentColor={THEME.mint}
          stage={6}
          />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[7]}>
          <SceneFullVideo
            src="private/Github_2026-12-01 20-01-04.mp4"
            badge="07 // GITHUB ACTIONS 24/7"
            title="tracker_cron.yml Live Cloud Run & CI Workflows (Real Recording)"
            accentColor={THEME.violet}
          stage={7}
          />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[8]}>
          <Scale1080p>
            <Scene7Outro />
          </Scale1080p>
        </TransitionSeries.Sequence>
      </TransitionSeries>

      {VOICEOVER_CUES.map((cue) => (
        <Sequence key={cue.file} from={cue.fromFrame}>
          <Audio src={staticFile(cue.file)} volume={1} />
        </Sequence>
      ))}
    </>
  );
};
