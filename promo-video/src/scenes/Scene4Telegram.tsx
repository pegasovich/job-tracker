import React from 'react';
import {
  AbsoluteFill,
  OffthreadVideo,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {Backdrop} from '../components/Backdrop';
import {THEME} from '../theme';

export const Scene4Telegram: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const leftSpring = spring({frame: frame - 4, fps, config: {damping: 16}});
  const windowSpring = spring({frame: frame - 10, fps, config: {damping: 15}});

  return (
    <AbsoluteFill style={{color: THEME.text, fontFamily: THEME.sans}}>
      <Backdrop chapter="Telegram Alerts" chapterIndex={4} totalChapters={7} />

      <div
        style={{
          position: 'absolute',
          inset: 0,
          padding: '112px 68px 50px',
          display: 'grid',
          gridTemplateColumns: '0.78fr 1.32fr',
          gap: 44,
          alignItems: 'center',
        }}
      >
        {/* Left Explanatory Column */}
        <div
          style={{
            opacity: leftSpring,
            transform: `translateY(${(1 - leftSpring) * 24}px)`,
          }}
        >
          <div style={{fontFamily: THEME.mono, fontSize: 14, color: THEME.mint, letterSpacing: '0.12em'}}>
            03 // INSTANT TELEGRAM DISPATCH
          </div>
          <h2 style={{margin: '10px 0 0', fontSize: 48, fontWeight: 800, lineHeight: 1.08, letterSpacing: '-0.03em'}}>
            Real Alert Stream, Zero Spam
          </h2>
          <p style={{fontSize: 20, lineHeight: 1.5, color: THEME.soft, marginTop: 18}}>
            Every verified match arrives formatted with provider badges, extracted salary / B2B day
            rates, strict remote confirmation, and escaped safe URLs.
          </p>

          <div style={{display: 'flex', flexDirection: 'column', gap: 12, marginTop: 26}}>
            {[
              'Source-specific badges for all 20 providers',
              'Salary & EUR/USD B2B day-rate extraction',
              'LinkedIn Easy Apply screening-question reminder',
              'Atomic persistence: never marks failed alerts as seen',
            ].map((point, idx) => {
              const pSpring = spring({frame: frame - (20 + idx * 8), fps, config: {damping: 16}});
              return (
                <div
                  key={point}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 12,
                    padding: '12px 16px',
                    borderRadius: 12,
                    backgroundColor: THEME.panel,
                    border: `1px solid ${THEME.border}`,
                    opacity: pSpring,
                    transform: `translateX(${(1 - pSpring) * -18}px)`,
                  }}
                >
                  <span style={{color: THEME.mint, fontFamily: THEME.mono, fontWeight: 800}}>✓</span>
                  <span style={{fontSize: 17, color: THEME.text}}>{point}</span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right Real Telegram Recording Frame */}
        <div
          style={{
            borderRadius: 22,
            backgroundColor: '#0e1422',
            border: `1.5px solid ${THEME.borderBright}`,
            boxShadow: '0 30px 80px rgba(0, 0, 0, 0.55)',
            overflow: 'hidden',
            transform: `translateY(${(1 - windowSpring) * 32}px)`,
            opacity: windowSpring,
            display: 'flex',
            flexDirection: 'column',
          }}
        >
          {/* Window Header */}
          <div
            style={{
              height: 44,
              padding: '0 18px',
              backgroundColor: '#1b2438',
              borderBottom: `1px solid ${THEME.border}`,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              flexShrink: 0,
            }}
          >
            <div style={{display: 'flex', alignItems: 'center', gap: 10}}>
              <span
                style={{
                  width: 9,
                  height: 9,
                  borderRadius: '50%',
                  backgroundColor: THEME.mint,
                  boxShadow: `0 0 10px ${THEME.mint}`,
                }}
              />
              <span style={{fontSize: 15, fontWeight: 700}}>Live Telegram Bot Feed (OBS Capture)</span>
            </div>
            <span style={{fontFamily: THEME.mono, fontSize: 12, color: THEME.mint}}>
              telegram_notifier.py · 2.2x
            </span>
          </div>

          {/* 16:9 Embedded Real Recording */}
          <div style={{width: '100%', aspectRatio: '16 / 9', backgroundColor: '#0a0d14'}}>
            <OffthreadVideo
              src={staticFile('private/2026-12-01 13-39-56.mp4')}
              muted
              playbackRate={2.2}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'contain',
              }}
            />
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
