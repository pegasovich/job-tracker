import React from 'react';
import {linearTiming, TransitionSeries} from '@remotion/transitions';
import {fade} from '@remotion/transitions/fade';
import {slide} from '@remotion/transitions/slide';
import {Scene0Chalkboard} from './scenes/Scene0Chalkboard';
import {SceneSourceSearch} from './scenes/SceneSourceSearch';
import {Scene3Pipeline} from './scenes/Scene3Pipeline';
import {Scene4Telegram} from './scenes/Scene4Telegram';
import {Scene5Extension} from './scenes/Scene5Extension';
import {Scene6SyncAndAtlas} from './scenes/Scene6SyncAndAtlas';
import {Scene7Outro} from './scenes/Scene7Outro';

export const TRANSITION_FRAMES = 15;
export const SCENE_DURATIONS = [255, 330, 255, 300, 240, 240, 210] as const;
export const TOTAL_DURATION_FRAMES =
  SCENE_DURATIONS.reduce((a, b) => a + b, 0) -
  (SCENE_DURATIONS.length - 1) * TRANSITION_FRAMES;

export const JobTrackerShowcase: React.FC = () => {
  const timing = linearTiming({durationInFrames: TRANSITION_FRAMES});

  return (
    <TransitionSeries>
      <TransitionSeries.Sequence durationInFrames={SCENE_DURATIONS[0]}>
        <Scene0Chalkboard />
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={fade()} timing={timing} />

      <TransitionSeries.Sequence durationInFrames={SCENE_DURATIONS[1]}>
        <SceneSourceSearch />
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={slide({direction: 'from-right'})} timing={timing} />

      <TransitionSeries.Sequence durationInFrames={SCENE_DURATIONS[2]}>
        <Scene3Pipeline />
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={fade()} timing={timing} />

      <TransitionSeries.Sequence durationInFrames={SCENE_DURATIONS[3]}>
        <Scene4Telegram />
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={slide({direction: 'from-right'})} timing={timing} />

      <TransitionSeries.Sequence durationInFrames={SCENE_DURATIONS[4]}>
        <Scene5Extension />
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={fade()} timing={timing} />

      <TransitionSeries.Sequence durationInFrames={SCENE_DURATIONS[5]}>
        <Scene6SyncAndAtlas />
      </TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={slide({direction: 'from-bottom'})} timing={timing} />

      <TransitionSeries.Sequence durationInFrames={SCENE_DURATIONS[6]}>
        <Scene7Outro />
      </TransitionSeries.Sequence>
    </TransitionSeries>
  );
};
