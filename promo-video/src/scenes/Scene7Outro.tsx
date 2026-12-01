import React from 'react';
import {AbsoluteFill, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {Backdrop} from '../components/Backdrop';
import {THEME} from '../theme';

export const Scene7Outro: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const headerSpring = spring({frame: frame - 4, fps, config: {damping: 16}});
  const card1 = spring({frame: frame - 14, fps, config: {damping: 16}});
  const card2 = spring({frame: frame - 24, fps, config: {damping: 16}});
  const ctaSpring = spring({frame: frame - 48, fps, config: {damping: 15}});

  return (
    <AbsoluteFill style={{color: THEME.text, fontFamily: THEME.sans}}>
      <Backdrop chapter="CI/CD & Quality Gate" chapterIndex={7} totalChapters={7} />

      <div
        style={{
          position: 'absolute',
          inset: 0,
          padding: '122px 96px 64px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
        }}
      >
        <div
          style={{
            opacity: headerSpring,
            transform: `translateY(${(1 - headerSpring) * 24}px)`,
          }}
        >
          <div style={{fontFamily: THEME.mono, fontSize: 14, color: THEME.mint, letterSpacing: '0.12em'}}>
            07 // PRODUCTION RELIABILITY &amp; SDET QUALITY GATE
          </div>
          <h2 style={{margin: '10px 0 0', fontSize: 56, fontWeight: 800, letterSpacing: '-0.03em'}}>
            Tested, Pinned, and Running 24/7
          </h2>
        </div>

        <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 28}}>
          {/* CI Gate Card */}
          <div
            style={{
              padding: '28px 32px',
              borderRadius: 20,
              backgroundColor: THEME.panel,
              border: `1px solid ${THEME.borderBright}`,
              opacity: card1,
              transform: `translateY(${(1 - card1) * 26}px)`,
            }}
          >
            <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
              <span style={{fontFamily: THEME.mono, fontSize: 14, color: THEME.mint}}>
                .github/workflows/tests.yml
              </span>
              <span
                style={{
                  padding: '5px 12px',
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
            <div style={{fontSize: 30, fontWeight: 700, marginTop: 14}}>
              451+ Pytest &amp; Node Extension Tests
            </div>
            <div
              style={{
                marginTop: 18,
                padding: '16px 18px',
                borderRadius: 12,
                backgroundColor: '#0c1019',
                fontFamily: THEME.mono,
                fontSize: 15,
                lineHeight: 1.6,
                color: THEME.soft,
              }}
            >
              <div>$ node --test chrome-extension/tests/*.test.js</div>
              <div style={{color: THEME.green}}>✓ autofill &amp; AI prompt suites passed</div>
              <div style={{marginTop: 6}}>$ pytest --cov=. --cov-report=term-missing</div>
              <div style={{color: THEME.green}}>✓ 451 tests collected · core coverage 90%+</div>
            </div>
          </div>

          {/* Cloud Cron Card */}
          <div
            style={{
              padding: '28px 32px',
              borderRadius: 20,
              backgroundColor: THEME.panel,
              border: `1px solid ${THEME.border}`,
              opacity: card2,
              transform: `translateY(${(1 - card2) * 26}px)`,
            }}
          >
            <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
              <span style={{fontFamily: THEME.mono, fontSize: 14, color: THEME.violet}}>
                .github/workflows/tracker_cron.yml
              </span>
              <span
                style={{
                  padding: '5px 12px',
                  borderRadius: 999,
                  backgroundColor: 'rgba(169, 154, 255, 0.16)',
                  color: THEME.violet,
                  fontFamily: THEME.mono,
                  fontSize: 12,
                  fontWeight: 700,
                }}
              >
                EVERY ~30 MIN
              </span>
            </div>
            <div style={{fontSize: 30, fontWeight: 700, marginTop: 14}}>
              Zero-Maintenance Cloud Execution
            </div>
            <div style={{display: 'flex', flexDirection: 'column', gap: 10, marginTop: 18}}>
              {[
                '1. gmail-jira-sync (SHA-pinned Actions & hash-pinned pip)',
                '2. track-jobs (main.py + SQLite merge_from() Git sync)',
                '3. sync-knowledge-base (updates public 3D Skills Atlas)',
              ].map((line) => (
                <div
                  key={line}
                  style={{
                    padding: '10px 14px',
                    borderRadius: 10,
                    backgroundColor: 'rgba(255,255,255,0.03)',
                    border: `1px solid ${THEME.border}`,
                    fontSize: 16,
                    color: THEME.soft,
                  }}
                >
                  {line}
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Closing Lockup */}
        <div
          style={{
            padding: '26px 34px',
            borderRadius: 20,
            background:
              'linear-gradient(120deg, rgba(134, 237, 202, 0.12), rgba(169, 154, 255, 0.12))',
            border: `1px solid ${THEME.borderBright}`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            opacity: ctaSpring,
            transform: `translateY(${(1 - ctaSpring) * 20}px)`,
          }}
        >
          <div>
            <div style={{fontSize: 28, fontWeight: 800}}>
              QA / SDET Remote Job Intelligence Platform
            </div>
            <div style={{fontSize: 17, color: THEME.soft, marginTop: 4}}>
              Scraping · Filtering · Telegram Alerts · Chrome AI Assistant · Jira Sync · 3D Atlas
            </div>
          </div>

          <div
            style={{
              padding: '12px 22px',
              borderRadius: 12,
              backgroundColor: '#0c1019',
              border: `1px solid ${THEME.border}`,
              fontFamily: THEME.mono,
              fontSize: 18,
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
