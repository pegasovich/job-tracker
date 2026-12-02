import React from 'react';
import {
  AbsoluteFill,
  interpolate,
  OffthreadVideo,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {StageRail} from '../components/StageRail';
import {THEME} from '../theme';

export type SceneFullVideoProps = {
  src: string;
  badge: string;
  title: string;
  accentColor?: string;
  stage?: number;
  playbackRate?: number;
  captureLabel?: string;
  videoZoom?: number;
  focusOrigin?: string;
};

export const SceneFullVideo: React.FC<SceneFullVideoProps> = ({
  src,
  badge,
  title,
  accentColor = THEME.mint,
  stage,
  playbackRate = 1,
  captureLabel = 'LIVE CAPTURE · 1× REAL-TIME · 2560×1440',
  videoZoom = 1.025,
  focusOrigin = '50% 50%',
}) => {
  const frame = useCurrentFrame();
  const {durationInFrames, fps} = useVideoConfig();
  const headerEnter = spring({frame, fps, config: {damping: 18, stiffness: 160}});
  const zoom = interpolate(frame, [0, Math.max(1, durationInFrames - 1)], [1, videoZoom], {
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#07090f',
        color: THEME.text,
        fontFamily: THEME.sans,
        display: 'flex',
        flexDirection: 'column',
      }}
    >
      {/* Slim HUD keeps the recording prominent while preserving scene context. */}
      <div
        style={{
          height: 64,
          padding: '0 28px',
          backgroundColor: '#101522',
          borderBottom: `1px solid ${THEME.border}`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexShrink: 0,
          opacity: headerEnter,
          transform: `translateY(${(1 - headerEnter) * -12}px)`,
        }}
      >
        <div style={{display: 'flex', alignItems: 'center', gap: 14}}>
          <span
            style={{
              width: 9,
              height: 9,
              borderRadius: '50%',
              backgroundColor: accentColor,
              boxShadow: `0 0 10px ${accentColor}`,
            }}
          />
          <span
            style={{
              fontFamily: THEME.mono,
              fontSize: 15,
              fontWeight: 700,
              color: accentColor,
              letterSpacing: '0.08em',
            }}
          >
            {badge}
          </span>
          <span style={{fontSize: 17, fontWeight: 700, color: THEME.text}}>{title}</span>
        </div>

        {stage && <StageRail activeStage={stage} accentColor={accentColor} />}

        <span style={{fontFamily: THEME.mono, fontSize: 12, color: THEME.soft}}>
          {captureLabel}
        </span>
      </div>

      {/* A restrained drift gives static screen recordings a camera-like feel. */}
      <div style={{flex: 1, width: '100%', minHeight: 0, backgroundColor: '#07090f', overflow: 'hidden'}}>
        <OffthreadVideo
          src={staticFile(src)}
          muted
          playbackRate={playbackRate}
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'contain',
            transform: `scale(${zoom})`,
            transformOrigin: focusOrigin,
          }}
        />
      </div>
    </AbsoluteFill>
  );
};
