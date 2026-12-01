import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {THEME} from '../theme';

type BackdropProps = {
  chapter: string;
  chapterIndex: number;
  totalChapters: number;
};

export const Backdrop: React.FC<BackdropProps> = ({
  chapter,
  chapterIndex,
  totalChapters,
}) => {
  const frame = useCurrentFrame();
  const {durationInFrames, fps} = useVideoConfig();
  const f = frame * (30 / fps);

  const driftX = Math.sin(f / 75) * 45;
  const driftY = Math.cos(f / 90) * 30;
  const progress = interpolate(frame, [0, Math.max(1, durationInFrames - 1)], [0, 1], {
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill
      style={{
        backgroundColor: THEME.bg,
        fontFamily: THEME.sans,
        color: THEME.text,
        overflow: 'hidden',
      }}
    >
      {/* Subtle architectural grid */}
      <div
        style={{
          position: 'absolute',
          inset: 0,
          backgroundImage: `radial-gradient(rgba(190, 199, 224, 0.11) 1px, transparent 1px)`,
          backgroundSize: '36px 36px',
          opacity: 0.45,
        }}
      />

      {/* Ambient radial glows */}
      <div
        style={{
          position: 'absolute',
          top: -220 + driftY,
          right: -140 + driftX,
          width: 980,
          height: 980,
          borderRadius: '50%',
          background:
            'radial-gradient(circle, rgba(169, 154, 255, 0.16) 0%, rgba(99, 102, 241, 0.05) 45%, transparent 72%)',
          filter: 'blur(20px)',
        }}
      />
      <div
        style={{
          position: 'absolute',
          bottom: -260 - driftY,
          left: -180 - driftX,
          width: 920,
          height: 920,
          borderRadius: '50%',
          background:
            'radial-gradient(circle, rgba(134, 237, 202, 0.14) 0%, rgba(58, 181, 151, 0.04) 48%, transparent 72%)',
          filter: 'blur(24px)',
        }}
      />

      {/* Top HUD bar */}
      <div
        style={{
          position: 'absolute',
          top: 34,
          left: 64,
          right: 64,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          zIndex: 30,
        }}
      >
        <div style={{display: 'flex', alignItems: 'center', gap: 14}}>
          <div
            style={{
              width: 34,
              height: 34,
              borderRadius: 10,
              border: `1px solid ${THEME.borderBright}`,
              backgroundColor: 'rgba(134, 237, 202, 0.08)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: THEME.mint,
              fontFamily: THEME.mono,
              fontWeight: 700,
              fontSize: 16,
              boxShadow: '0 0 24px rgba(134, 237, 202, 0.16)',
            }}
          >
            QA
          </div>
          <div style={{display: 'flex', flexDirection: 'column'}}>
            <span
              style={{
                fontFamily: THEME.mono,
                fontSize: 13,
                letterSpacing: '0.14em',
                fontWeight: 700,
                color: THEME.text,
              }}
            >
              JOB-TRACKER // REMOTE QA INTELLIGENCE
            </span>
            <span style={{fontSize: 13, color: THEME.muted}}>
              Ireland · EU · Worldwide Automation Pipeline
            </span>
          </div>
        </div>

        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 12,
            padding: '8px 16px',
            borderRadius: 999,
            backgroundColor: THEME.panel,
            border: `1px solid ${THEME.border}`,
          }}
        >
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: '50%',
              backgroundColor: THEME.mint,
              boxShadow: `0 0 12px ${THEME.mint}`,
            }}
          />
          <span
            style={{
              fontFamily: THEME.mono,
              fontSize: 13,
              color: THEME.mint,
              letterSpacing: '0.08em',
            }}
          >
            {String(chapterIndex).padStart(2, '0')} / {String(totalChapters).padStart(2, '0')} ·{' '}
            {chapter.toUpperCase()}
          </span>
        </div>
      </div>

      {/* Bottom progress hairline */}
      <div
        style={{
          position: 'absolute',
          bottom: 0,
          left: 0,
          right: 0,
          height: 4,
          backgroundColor: 'rgba(255,255,255,0.05)',
          zIndex: 40,
        }}
      >
        <div
          style={{
            height: '100%',
            width: `${progress * 100}%`,
            background: `linear-gradient(90deg, ${THEME.mint}, ${THEME.violet})`,
          }}
        />
      </div>
    </AbsoluteFill>
  );
};
