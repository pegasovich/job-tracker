import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {Backdrop} from '../components/Backdrop';
import {THEME} from '../theme';

const PAIN_POINTS = [
  {label: '"Remote" -> Germany Only', tag: 'FAKE REMOTE'},
  {label: 'Senior Backend / DevOps', tag: 'FALSE POSITIVE'},
  {label: 'US Persons / W2 Only', tag: 'GEO TRAP'},
  {label: 'Cross-posted x4 Boards', tag: 'DUPLICATE SPAM'},
];

const METRICS = [
  {value: '20', label: 'Enabled Providers'},
  {value: '4-Stage', label: 'Quality Funnel'},
  {value: '30 min', label: 'Cloud Cron Cadence'},
  {value: '450+', label: 'Automated Tests'},
];

export const Scene1Hero: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const titleSpring = spring({frame: frame - 6, fps, config: {damping: 16, stiffness: 120}});
  const subOpacity = interpolate(frame, [16, 36], [0, 1], {extrapolateRight: 'clamp'});
  const scanX = interpolate(frame, [45, 115], [-200, 1980], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill style={{color: THEME.text, fontFamily: THEME.sans}}>
      <Backdrop chapter="Overview" chapterIndex={1} totalChapters={7} />

      <div
        style={{
          position: 'absolute',
          inset: 0,
          padding: '125px 96px 76px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
        }}
      >
        {/* Upper hero */}
        <div style={{maxWidth: 1220}}>
          <div
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 10,
              padding: '8px 16px',
              borderRadius: 999,
              border: `1px solid ${THEME.borderBright}`,
              backgroundColor: 'rgba(134, 237, 202, 0.08)',
              fontFamily: THEME.mono,
              fontSize: 14,
              color: THEME.mint,
              letterSpacing: '0.1em',
              marginBottom: 26,
              opacity: interpolate(frame, [0, 15], [0, 1], {extrapolateRight: 'clamp'}),
            }}
          >
            <span>AUTONOMOUS JOB INTELLIGENCE FOR QA &amp; SDET</span>
          </div>

          <h1
            style={{
              margin: 0,
              fontSize: 78,
              lineHeight: 1.04,
              fontWeight: 800,
              letterSpacing: '-0.035em',
              transform: `translateY(${(1 - titleSpring) * 32}px)`,
              opacity: titleSpring,
            }}
          >
            Remote QA Search,{' '}
            <span
              style={{
                background: `linear-gradient(120deg, ${THEME.mint} 10%, ${THEME.blue} 55%, ${THEME.violet} 95%)`,
                WebkitBackgroundClip: 'text',
                WebkitTextFillColor: 'transparent',
              }}
            >
              Automated End-to-End.
            </span>
          </h1>

          <p
            style={{
              marginTop: 22,
              fontSize: 28,
              lineHeight: 1.4,
              color: THEME.soft,
              maxWidth: 1040,
              opacity: subOpacity,
            }}
          >
            Aggregates global boards &amp; direct ATS APIs, eliminates fake-remote &amp; domestic
            noise, alerts via Telegram, assists applications with Gemini, and syncs replies into
            Jira &amp; a 3D Skills Atlas.
          </p>
        </div>

        {/* Pain points cleared by scanner beam */}
        <div style={{position: 'relative', padding: '18px 0'}}>
          <div style={{display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 20}}>
            {PAIN_POINTS.map((item, idx) => {
              const cardX = 96 + idx * 440;
              const cleared = scanX > cardX + 180;
              const enter = spring({
                frame: frame - (26 + idx * 6),
                fps,
                config: {damping: 16},
              });

              return (
                <div
                  key={item.label}
                  style={{
                    padding: '20px 22px',
                    borderRadius: 16,
                    backgroundColor: cleared
                      ? 'rgba(134, 237, 202, 0.08)'
                      : 'rgba(255, 129, 144, 0.08)',
                    border: `1px solid ${
                      cleared ? 'rgba(134, 237, 202, 0.45)' : 'rgba(255, 129, 144, 0.35)'
                    }`,
                    transform: `translateY(${(1 - enter) * 24}px)`,
                    opacity: enter,
                  }}
                >
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      marginBottom: 10,
                      fontFamily: THEME.mono,
                      fontSize: 12,
                      letterSpacing: '0.08em',
                      color: cleared ? THEME.mint : THEME.red,
                    }}
                  >
                    <span>{cleared ? 'BLOCKED AUTOMATICALLY' : item.tag}</span>
                    <span>{cleared ? '✓' : '✕'}</span>
                  </div>
                  <div
                    style={{
                      fontSize: 20,
                      fontWeight: 600,
                      color: cleared ? THEME.muted : THEME.text,
                      textDecoration: cleared ? 'line-through' : 'none',
                    }}
                  >
                    {item.label}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Vertical scanner line */}
          {frame >= 45 && frame <= 118 && (
            <div
              style={{
                position: 'absolute',
                top: -12,
                bottom: -12,
                left: scanX - 96,
                width: 4,
                background: `linear-gradient(180deg, transparent, ${THEME.mint}, transparent)`,
                boxShadow: `0 0 36px 8px rgba(134, 237, 202, 0.45)`,
                pointerEvents: 'none',
              }}
            />
          )}
        </div>

        {/* Bottom KPI strip */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(4, 1fr)',
            gap: 20,
            paddingTop: 12,
          }}
        >
          {METRICS.map((m, idx) => {
            const kpiSpring = spring({
              frame: frame - (70 + idx * 7),
              fps,
              config: {damping: 16},
            });
            return (
              <div
                key={m.label}
                style={{
                  padding: '20px 24px',
                  borderRadius: 16,
                  backgroundColor: THEME.panel,
                  border: `1px solid ${THEME.border}`,
                  transform: `translateY(${(1 - kpiSpring) * 22}px)`,
                  opacity: kpiSpring,
                }}
              >
                <div
                  style={{
                    fontSize: 40,
                    fontWeight: 800,
                    color: THEME.mint,
                    fontFamily: THEME.mono,
                    lineHeight: 1.1,
                  }}
                >
                  {m.value}
                </div>
                <div style={{fontSize: 16, color: THEME.muted, marginTop: 6}}>{m.label}</div>
              </div>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};
