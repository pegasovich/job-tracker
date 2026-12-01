import React from 'react';
import {Audio, Sequence, staticFile} from 'remotion';
import {linearTiming, TransitionSeries} from '@remotion/transitions';
import {fade} from '@remotion/transitions/fade';
import {Scale1080p} from './components/Scale1080p';
import {Scene0Chalkboard} from './scenes/Scene0Chalkboard';
import {SceneSourceSearch} from './scenes/SceneSourceSearch';
import {Scene3Pipeline} from './scenes/Scene3Pipeline';
import {SceneFullVideo} from './scenes/SceneFullVideo';
import {SceneTelegramCards} from './scenes/SceneTelegramCards';
import {Scene5Extension} from './scenes/Scene5Extension';
import {SceneAtlas2K} from './scenes/SceneAtlas2K';
import {Scene7Outro} from './scenes/Scene7Outro';
import {THEME} from './theme';

export const TRANSITION_FRAMES = 12;

// Exact 1x real-time durations at 30fps for remade OBS recordings:
// GitHub Actions: 99.83s = 2995f | Telegram: 44.95s = 1349f | Chrome Extension: 31.00s = 930f | Jira: 43.30s = 1299f
const DURATIONS = [
  255,  // 0: Chalkboard full workflow draw (8.5s)
  54,   // 1: Highlight -> Step 1 (1.8s)
  330,  // 2: Live 20-source search (11.0s)
  2995, // 3: Real GitHub Actions OBS recording @ 1x immediately after source scan (99.83s)
  54,   // 4: Highlight -> Step 2 (1.8s)
  255,  // 5: 4-Stage filter funnel (8.5s)
  54,   // 6: Highlight -> Step 3 (1.8s)
  1349, // 7: Real Telegram OBS recording @ 1x (44.95s)
  195,  // 8: Animated Telegram card anatomy (6.5s)
  54,   // 9: Highlight -> Step 4 (1.8s)
  930,  // 10: Real Chrome Extension OBS recording @ 1x (31.00s)
  240,  // 11: Chrome Extension MV3 animation (8.0s)
  54,   // 12: Highlight -> Step 5 (1.8s)
  1299, // 13: Real Jira OBS recording @ 1x (43.30s)
  54,   // 14: Highlight -> Step 6 (1.8s)
  210,  // 15: Dedicated 2K 3D QA Skills Atlas (7.0s)
  180,  // 16: CI/CD & Quality Gate Outro (6.0s)
] as const;

const getSceneStartFrame = (sceneIndex: number): number => {
  let frame = 0;
  for (let i = 0; i < sceneIndex; i++) {
    frame += DURATIONS[i] - TRANSITION_FRAMES;
  }
  return frame;
};

export const VOICEOVER_CUES = [
  {file: 'voice/00-intro.mp3', fromFrame: 5},
  {file: 'voice/01-sources.mp3', fromFrame: getSceneStartFrame(1)},
  {file: 'voice/07-github.mp3', fromFrame: getSceneStartFrame(3)},
  {file: 'voice/02-filters.mp3', fromFrame: getSceneStartFrame(4)},
  {file: 'voice/03-telegram.mp3', fromFrame: getSceneStartFrame(6)},
  {file: 'voice/04-extension.mp3', fromFrame: getSceneStartFrame(9)},
  {file: 'voice/05-jira.mp3', fromFrame: getSceneStartFrame(12)},
  {file: 'voice/06-atlas.mp3', fromFrame: getSceneStartFrame(14)},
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
            <Scene0Chalkboard highlightStep={1} />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[2]}>
          <Scale1080p>
            <SceneSourceSearch />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[3]}>
          <SceneFullVideo
            src="private/Github_2026-12-01 16-10-53.mp4"
            badge="07 // GITHUB ACTIONS 24/7"
            title="tracker_cron.yml Live Cloud Run (Real Recording)"
            accentColor={THEME.violet}
          />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[4]}>
          <Scale1080p>
            <Scene0Chalkboard highlightStep={2} />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[5]}>
          <Scale1080p>
            <Scene3Pipeline />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[6]}>
          <Scale1080p>
            <Scene0Chalkboard highlightStep={3} />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[7]}>
          <SceneFullVideo
            src="private/telegram_2026-12-01 15-38-40.mp4"
            badge="03 // TELEGRAM BOT FEED"
            title="Live Delivered Alerts (Real Recording)"
            accentColor={THEME.mint}
          />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[8]}>
          <Scale1080p>
            <SceneTelegramCards />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[9]}>
          <Scale1080p>
            <Scene0Chalkboard highlightStep={4} />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[10]}>
          <SceneFullVideo
            src="private/chrome-extension_2026-12-01 16-24-46.mp4"
            badge="04 // CHROME EXTENSION (MV3)"
            title="AI Cover Letters & Universal Autofill (Real Recording)"
            accentColor={THEME.orange}
          />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[11]}>
          <Scale1080p>
            <Scene5Extension />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[12]}>
          <Scale1080p>
            <Scene0Chalkboard highlightStep={5} />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[13]}>
          <SceneFullVideo
            src="private/Jira 2026-12-01 16-01-45.mp4"
            badge="05 // GMAIL → JIRA SYNC"
            title="Automated Jira Project JA & PDF Proof (Real Recording)"
            accentColor={THEME.blue}
          />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[14]}>
          <Scale1080p>
            <Scene0Chalkboard highlightStep={6} />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[15]}>
          <SceneAtlas2K />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[16]}>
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
