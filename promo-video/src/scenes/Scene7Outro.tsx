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

export const Scene7Outro: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const headerSpring = spring({frame: frame - 4, fps, config: {damping: 16}});
  const card1 = spring({frame: frame - 12, fps, config: {damping: 16}});
  const card2 = spring({frame: frame - 18, fps, config: {damping: 16}});
  const ctaSpring = spring({frame: frame - 36, fps, config: {damping: 15}});

  return (
    <AbsoluteFill style={{color: THEME.text, fontFamily: THEME.sans}}>
      <Backdrop chapter="CI/CD & Quality Gate" chapterIndex={7} totalChapters={7} />

      <div
        style={{
          position: 'absolute',
          inset: 0,
          padding: '112px 72px 48px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
        }}
      >
        <div
          style={{
            opacity: headerSpring,
            transform: `translateY(${(1 - headerSpring) * 20}px)`,
          }}
        >
          <div style={{fontFamily: THEME.mono, fontSize: 13.5, color: THEME.mint, letterSpacing: '0.12em'}}>
            07 // PRODUCTION RELIABILITY &amp; SDET QUALITY GATE
          </div>
          <h2 style={{margin: '6px 0 0', fontSize: 48, fontWeight: 800, letterSpacing: '-0.03em'}}>
            Tested, Pinned, and Running 24/7 on GitHub Actions
          </h2>
        </div>

        <div
          style={{
            display: 'grid',
            gridTemplateColumns: '0.88fr 1.12fr',
            gap: 28,
            flex: 1,
            margin: '20px 0',
            minHeight: 0,
          }}
        >
          {/* Left Column: CI Gate + Cloud Cron Summary */}
          <div
            style={{
              padding: '24px 26px',
              borderRadius: 20,
              backgroundColor: THEME.panel,
              border: `1px solid ${THEME.borderBright}`,
              opacity: card1,
              transform: `translateY(${(1 - card1) * 24}px)`,
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'space-between',
            }}
          >
            <div>
              <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
                <span style={{fontFamily: THEME.mono, fontSize: 13, color: THEME.mint}}>
                  .github/workflows/tests.yml
                </span>
                <span
                  style={{
                    padding: '4px 12px',
                    borderRadius: 999,
                    backgroundColor: 'rgba(132, 223, 181, 0.16)',
                    color: THEME.green,
                    fontFamily: THEME.mono,
                    fontSize: 12,
                    fontWeight: 700,
                  }}
                >
                  PASSING ✓
                </span>
              </div>
              <div style={{fontSize: 28, fontWeight: 700, marginTop: 10}}>
                451 Pytest &amp; 17 Node Tests
              </div>
              <div
                style={{
                  marginTop: 14,
                  padding: '14px 16px',
                  borderRadius: 12,
                  backgroundColor: '#0c1019',
                  fontFamily: THEME.mono,
                  fontSize: 14,
                  lineHeight: 1.55,
                  color: THEME.soft,
                }}
              >
                <div>$ node --test chrome-extension/tests/*.test.js</div>
                <div style={{color: THEME.green}}>✓ 17 extension tests passed</div>
                <div style={{marginTop: 6}}>$ pytest --cov=. --cov-report=term-missing</div>
                <div style={{color: THEME.green}}>✓ 451 passed · core coverage 90%+</div>
              </div>
            </div>

            <div style={{display: 'flex', flexDirection: 'column', gap: 8, marginTop: 14}}>
              <div style={{fontFamily: THEME.mono, fontSize: 12.5, color: THEME.violet}}>
                .github/workflows/tracker_cron.yml · EVERY ~30 MIN
              </div>
              {[
                '1. gmail-jira-sync (SHA-pinned Actions & hash-pinned pip)',
                '2. track-jobs (main.py + SQLite merge_from() Git sync)',
                '3. sync-knowledge-base (updates public 3D Skills Atlas)',
              ].map((line) => (
                <div
                  key={line}
                  style={{
                    padding: '9px 12px',
                    borderRadius: 10,
                    backgroundColor: 'rgba(255,255,255,0.03)',
                    border: `1px solid ${THEME.border}`,
                    fontSize: 14.5,
                    color: THEME.soft,
                  }}
                >
                  {line}
                </div>
              ))}
            </div>
          </div>

          {/* Right Column: Real GitHub Actions OBS Recording */}
          <div
            style={{
              padding: '20px 22px',
              borderRadius: 20,
              backgroundColor: THEME.panel,
              border: `1px solid ${THEME.border}`,
              opacity: card2,
              transform: `translateY(${(1 - card2) * 24}px)`,
              display: 'flex',
              flexDirection: 'column',
            }}
          >
            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                marginBottom: 12,
              }}
            >
              <div style={{display: 'flex', alignItems: 'center', gap: 10}}>
                <span
                  style={{
                    width: 9,
                    height: 9,
                    borderRadius: '50%',
                    backgroundColor: THEME.violet,
                    boxShadow: `0 0 10px ${THEME.violet}`,
                  }}
                />
                <span style={{fontSize: 16, fontWeight: 700}}>
                  Live GitHub Actions Run (OBS Capture)
                </span>
              </div>
              <span style={{fontFamily: THEME.mono, fontSize: 12, color: THEME.violet}}>
                tracker_cron.yml · 6x
              </span>
            </div>

            <div
              style={{
                flex: 1,
                borderRadius: 14,
                overflow: 'hidden',
                backgroundColor: '#0a0d14',
                border: `1px solid ${THEME.border}`,
              }}
            >
              <OffthreadVideo
                src={staticFile('private/2026-12-01 13-49-33.mp4')}
                muted
                playbackRate={6.0}
                style={{
                  width: '100%',
                  height: '100%',
                  objectFit: 'contain',
                }}
              />
            </div>
          </div>
        </div>

        {/* Closing Lockup */}
        <div
          style={{
            padding: '20px 28px',
            borderRadius: 18,
            background:
              'linear-gradient(120deg, rgba(134, 237, 202, 0.12), rgba(169, 154, 255, 0.12))',
            border: `1px solid ${THEME.borderBright}`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            opacity: ctaSpring,
            transform: `translateY(${(1 - ctaSpring) * 16}px)`,
          }}
        >
          <div>
            <div style={{fontSize: 24, fontWeight: 800}}>
              QA / SDET Remote Job Intelligence Platform
            </div>
            <div style={{fontSize: 15.5, color: THEME.soft, marginTop: 3}}>
              Scraping · Filtering · Telegram Alerts · Chrome AI Assistant · Jira Sync · 3D Atlas
            </div>
          </div>

          <div
            style={{
              padding: '10px 20px',
              borderRadius: 12,
              backgroundColor: '#0c1019',
              border: `1px solid ${THEME.border}`,
              fontFamily: THEME.mono,
              fontSize: 17,
              color: THEME.mint,
            }}
          >
            github.com/pegasovich/job-tracker
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
