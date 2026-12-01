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

// Exact 1x real-time durations at 30fps for OBS recordings:
// Telegram: 26.42s = 793f | Jira: 64.12s = 1924f | GitHub Actions: 99.12s = 2974f
const DURATIONS = [
  255,  // 0: Chalkboard full workflow draw (8.5s)
  54,   // 1: Pointer -> Step 1 (1.8s)
  330,  // 2: Live 20-source search (11.0s)
  54,   // 3: Pointer -> Step 2 (1.8s)
  255,  // 4: 4-Stage filter funnel (8.5s)
  54,   // 5: Pointer -> Step 3 (1.8s)
  793,  // 6: Real Telegram OBS recording @ 1x (26.4s)
  195,  // 7: Animated Telegram card anatomy (6.5s)
  54,   // 8: Pointer -> Step 4 (1.8s)
  240,  // 9: Chrome Extension MV3 animation (8.0s)
  54,   // 10: Pointer -> Step 5 (1.8s)
  1924, // 11: Real Jira OBS recording @ 1x (64.1s)
  54,   // 12: Pointer -> Step 6 (1.8s)
  210,  // 13: Dedicated 2K 3D QA Skills Atlas (7.0s)
  54,   // 14: Pointer -> Step 7 (1.8s)
  2974, // 15: Real GitHub Actions OBS recording @ 1x (99.1s)
  180,  // 16: CI/CD & Quality Gate Outro (6.0s)
] as const;

export const VOICEOVER_CUES = [
  {file: 'voice/00-intro.mp3', fromFrame: 5},
  {file: 'voice/01-sources.mp3', fromFrame: 243},
  {file: 'voice/02-filters.mp3', fromFrame: 603},
  {file: 'voice/03-telegram.mp3', fromFrame: 888},
  {file: 'voice/04-extension.mp3', fromFrame: 1894},
  {file: 'voice/05-jira.mp3', fromFrame: 2164},
  {file: 'voice/06-atlas.mp3', fromFrame: 4118},
  {file: 'voice/07-github.mp3', fromFrame: 4358},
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
          <Scale1080p>
            <Scene0Chalkboard highlightStep={2} prevStep={1} />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[4]}>
          <Scale1080p>
            <Scene3Pipeline />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[5]}>
          <Scale1080p>
            <Scene0Chalkboard highlightStep={3} prevStep={2} />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[6]}>
          <SceneFullVideo
            src="private/2026-12-01 13-39-56.mp4"
            badge="03 // TELEGRAM BOT FEED"
            title="Live Delivered Alerts (Real Recording)"
            accentColor={THEME.mint}
          />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[7]}>
          <Scale1080p>
            <SceneTelegramCards />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[8]}>
          <Scale1080p>
            <Scene0Chalkboard highlightStep={4} prevStep={3} />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[9]}>
          <Scale1080p>
            <Scene5Extension />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[10]}>
          <Scale1080p>
            <Scene0Chalkboard highlightStep={5} prevStep={4} />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[11]}>
          <SceneFullVideo
            src="private/2026-12-01 13-43-46.mp4"
            badge="05 // GMAIL → JIRA SYNC"
            title="Automated Jira Project JA & PDF Proof (Real Recording)"
            accentColor={THEME.blue}
          />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[12]}>
          <Scale1080p>
            <Scene0Chalkboard highlightStep={6} prevStep={5} />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[13]}>
          <SceneAtlas2K />
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[14]}>
          <Scale1080p>
            <Scene0Chalkboard highlightStep={7} prevStep={6} />
          </Scale1080p>
        </TransitionSeries.Sequence>
        <TransitionSeries.Transition presentation={fade()} timing={t} />

        <TransitionSeries.Sequence durationInFrames={DURATIONS[15]}>
          <SceneFullVideo
            src="private/2026-12-01 13-49-33.mp4"
            badge="07 // GITHUB ACTIONS 24/7"
            title="tracker_cron.yml Live Cloud Run (Real Recording)"
            accentColor={THEME.violet}
          />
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
