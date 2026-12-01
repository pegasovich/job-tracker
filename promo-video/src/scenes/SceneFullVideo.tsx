import React from 'react';
import {AbsoluteFill, OffthreadVideo, staticFile} from 'remotion';
import {THEME} from '../theme';

export type SceneFullVideoProps = {
  src: string;
  badge: string;
  title: string;
  accentColor?: string;
};

export const SceneFullVideo: React.FC<SceneFullVideoProps> = ({
  src,
  badge,
  title,
  accentColor = THEME.mint,
}) => {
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
      {/* Slim top HUD bar so 96%+ of 2560x1440 is the crisp 1x recording */}
      <div
        style={{
          height: 50,
          padding: '0 28px',
          backgroundColor: '#101522',
          borderBottom: `1px solid ${THEME.border}`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexShrink: 0,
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
          <span style={{fontSize: 18, fontWeight: 700, color: THEME.text}}>{title}</span>
        </div>

        <span
          style={{
            fontFamily: THEME.mono,
            fontSize: 14,
            color: THEME.soft,
            padding: '4px 12px',
            borderRadius: 999,
            backgroundColor: 'rgba(255, 255, 255, 0.05)',
            border: `1px solid ${THEME.border}`,
          }}
        >
          LIVE CAPTURE · 1x REAL-TIME · 2560×1440
        </span>
      </div>

      {/* Full-detail native 1x OBS video */}
      <div style={{flex: 1, width: '100%', minHeight: 0, backgroundColor: '#07090f'}}>
        <OffthreadVideo
          src={staticFile(src)}
          muted
          playbackRate={1}
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'contain',
          }}
        />
      </div>
    </AbsoluteFill>
  );
};
