import React from 'react';
import {
  AbsoluteFill,
  Img,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {THEME} from '../theme';

export const SceneAtlas2K: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const enterSpring = spring({frame: frame - 4, fps, config: {damping: 16}});
  const zoom = interpolate(frame, [10, 200], [1.0, 1.035], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill
      style={{
        backgroundColor: '#10131b',
        color: THEME.text,
        fontFamily: THEME.sans,
        display: 'flex',
        flexDirection: 'column',
      }}
    >
      {/* Slim Top Bar */}
      <div
        style={{
          height: 56,
          padding: '0 32px',
          backgroundColor: '#141926',
          borderBottom: `1px solid ${THEME.borderBright}`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexShrink: 0,
          opacity: enterSpring,
        }}
      >
        <div style={{display: 'flex', alignItems: 'center', gap: 14}}>
          <span
            style={{
              fontFamily: THEME.mono,
              fontSize: 15,
              fontWeight: 700,
              color: THEME.mint,
              letterSpacing: '0.08em',
            }}
          >
            06 // 3D QA SKILLS ATLAS
          </span>
          <span style={{fontSize: 20, fontWeight: 700}}>
            127.0.0.1:8765 — knowledge-base/index.html
          </span>
        </div>

        <div style={{display: 'flex', gap: 14, fontFamily: THEME.mono, fontSize: 14}}>
          <span style={{color: THEME.mint}}>80 Vacancies · 242 Requirements</span>
          <span style={{color: THEME.soft}}>dedupeKey · Evidence-Linked</span>
        </div>
      </div>

      {/* Full-Screen 2K QA Skills Atlas */}
      <div
        style={{
          flex: 1,
          width: '100%',
          minHeight: 0,
          overflow: 'hidden',
          backgroundColor: '#10131b',
          opacity: enterSpring,
        }}
      >
        <Img
          src={staticFile('sources/skills-atlas.png')}
          style={{
            width: '100%',
            height: '100%',
            objectFit: 'contain',
            transform: `scale(${zoom})`,
          }}
        />
      </div>
    </AbsoluteFill>
  );
};
