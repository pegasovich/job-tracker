import React from 'react';
import {Composition} from 'remotion';
import {JobTrackerShowcase, TOTAL_DURATION_FRAMES} from './JobTrackerShowcase';
import {HIGHLIGHTS_DURATION_FRAMES, JobTrackerHighlights} from './JobTrackerHighlights';
import {FPS, HEIGHT, WIDTH} from './theme';

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="JobTrackerShowcase"
        component={JobTrackerShowcase}
        durationInFrames={TOTAL_DURATION_FRAMES}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
      />
      <Composition
        id="JobTrackerHighlights"
        component={JobTrackerHighlights}
        durationInFrames={HIGHLIGHTS_DURATION_FRAMES}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
      />
    </>
  );
};
