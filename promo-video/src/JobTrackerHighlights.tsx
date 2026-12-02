import React from 'react';
import {AbsoluteFill} from 'remotion';
import {linearTiming, TransitionSeries} from '@remotion/transitions';
import {slide} from '@remotion/transitions/slide';
import {Scale1080p} from './components/Scale1080p';
import {StageRail} from './components/StageRail';
import {Scene0Chalkboard} from './scenes/Scene0Chalkboard';
import {SceneSourceSearch} from './scenes/SceneSourceSearch';
import {Scene3Pipeline} from './scenes/Scene3Pipeline';
import {SceneFullVideo} from './scenes/SceneFullVideo';
import {Scene7Outro} from './scenes/Scene7Outro';
import {THEME} from './theme';

const TRANSITION_FRAMES = 30;

const DURATIONS = [
  600, // System overview
  960, // Sources
  960, // Filter funnel
  600, // Telegram
  540, // Chrome extension
  540, // Jira
  480, // Skills atlas
  600, // GitHub Actions
  720, // Closing card
] as const;

export const HIGHLIGHTS_DURATION_FRAMES =
  DURATIONS.reduce((sum, duration) => sum + duration, 0) -
  (DURATIONS.length - 1) * TRANSITION_FRAMES;

const HighlightFrame: React.FC<{stage: number; accentColor?: string; children: React.ReactNode}> = ({
  stage,
  accentColor,
  children,
}) => (
  <AbsoluteFill>
    {children}
    <div style={{position: 'absolute', left: 36, right: 36, bottom: 22, zIndex: 50}}>
      <StageRail activeStage={stage} accentColor={accentColor} floating />
    </div>
  </AbsoluteFill>
);

export const JobTrackerHighlights: React.FC = () => {
  const timing = linearTiming({durationInFrames: TRANSITION_FRAMES});

  return (
    <TransitionSeries>
      <TransitionSeries.Sequence durationInFrames={DURATIONS[0]}>
        <HighlightFrame stage={1}>
          <Scale1080p>
            <Scene0Chalkboard highlightStep={1} />
          </Scale1080p>
        </HighlightFrame>
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={slide({direction: 'from-right'})} timing={timing} />

      <TransitionSeries.Sequence durationInFrames={DURATIONS[1]}>
        <HighlightFrame stage={1}>
          <Scale1080p>
            <SceneSourceSearch />
          </Scale1080p>
        </HighlightFrame>
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={slide({direction: 'from-bottom'})} timing={timing} />

      <TransitionSeries.Sequence durationInFrames={DURATIONS[2]}>
        <HighlightFrame stage={2} accentColor={THEME.orange}>
          <Scale1080p>
            <Scene3Pipeline />
          </Scale1080p>
        </HighlightFrame>
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={slide({direction: 'from-right'})} timing={timing} />

      <TransitionSeries.Sequence durationInFrames={DURATIONS[3]}>
        <HighlightFrame stage={3}>
          <SceneFullVideo
            src="private/telegram_2026-12-01 15-38-40.mp4"
            badge="03 // TELEGRAM BOT FEED"
            title="Verified jobs arrive ready to review"
            accentColor={THEME.mint}
            captureLabel="HIGHLIGHTS CUT · 1.45× PLAYBACK"
            playbackRate={1.45}
            videoZoom={1.42}
            focusOrigin="8% 50%"
          />
        </HighlightFrame>
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={slide({direction: 'from-right'})} timing={timing} />

      <TransitionSeries.Sequence durationInFrames={DURATIONS[4]}>
        <HighlightFrame stage={4} accentColor={THEME.orange}>
          <SceneFullVideo
            src="private/chrome-extension_2026-12-01 16-24-46.mp4"
            badge="04 // CHROME EXTENSION (MV3)"
            title="Truthful AI assistance, ready for human review"
            accentColor={THEME.orange}
            captureLabel="HIGHLIGHTS CUT · 1.35× PLAYBACK"
            playbackRate={1.35}
          />
        </HighlightFrame>
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={slide({direction: 'from-bottom'})} timing={timing} />

      <TransitionSeries.Sequence durationInFrames={DURATIONS[5]}>
        <HighlightFrame stage={5} accentColor={THEME.blue}>
          <SceneFullVideo
            src="private/Jira 2026-12-01 16-01-45.mp4"
            badge="05 // GMAIL → JIRA SYNC"
            title="Evidence and application updates stay connected"
            accentColor={THEME.blue}
            captureLabel="HIGHLIGHTS CUT · 1.4× PLAYBACK"
            playbackRate={1.4}
          />
        </HighlightFrame>
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={slide({direction: 'from-right'})} timing={timing} />

      <TransitionSeries.Sequence durationInFrames={DURATIONS[6]}>
        <HighlightFrame stage={6}>
          <SceneFullVideo
            src="private/Graph_2026-12-01 20-15-07.mp4"
            badge="06 // 3D QA SKILLS ATLAS"
            title="Requirements stay linked to source evidence"
            accentColor={THEME.mint}
            captureLabel="HIGHLIGHTS CUT · 1.35× PLAYBACK"
            playbackRate={1.35}
          />
        </HighlightFrame>
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={slide({direction: 'from-bottom'})} timing={timing} />

      <TransitionSeries.Sequence durationInFrames={DURATIONS[7]}>
        <HighlightFrame stage={7} accentColor={THEME.violet}>
          <SceneFullVideo
            src="private/Github_2026-12-01 20-01-04.mp4"
            badge="07 // GITHUB ACTIONS 24/7"
            title="Cloud automation keeps the pipeline moving"
            accentColor={THEME.violet}
            captureLabel="HIGHLIGHTS CUT · 1.45× PLAYBACK"
            playbackRate={1.45}
          />
        </HighlightFrame>
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={slide({direction: 'from-right'})} timing={timing} />

      <TransitionSeries.Sequence durationInFrames={DURATIONS[8]}>
        <HighlightFrame stage={7} accentColor={THEME.violet}>
          <Scale1080p>
            <Scene7Outro />
          </Scale1080p>
        </HighlightFrame>
      </TransitionSeries.Sequence>
    </TransitionSeries>
  );
};
