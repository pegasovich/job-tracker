import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {Backdrop} from '../components/Backdrop';
import {THEME} from '../theme';

const PROVIDER_GROUPS = [
  {
    title: 'Direct Company ATS',
    subtitle: 'Parallel fetch (ATS_MAX_WORKERS=4)',
    color: THEME.mint,
    y: 230,
    items: [
      'Greenhouse (45+ boards)',
      'Ashby (Linear, OpenAI, Cursor)',
      'Lever (Spotify, SonarSource)',
      'Workable · SmartRecruiters',
    ],
  },
  {
    title: 'Global & EU Boards',
    subtitle: 'Schema.org, RSS & Open REST APIs',
    color: THEME.blue,
    y: 425,
    items: ['Djinni.co', 'DOU.ua (QA RSS)', 'Arbeitnow EU API'],
  },
  {
    title: 'Curated 100% Remote',
    subtitle: 'Timezone & EMEA overlap verified',
    color: THEME.violet,
    y: 620,
    items: [
      'Himalayas · Remotive',
      'WeWorkRemotely · Jobicy',
      'Remote OK · Working Nomads',
    ],
  },
  {
    title: 'Ireland & Kerry Focus',
    subtitle: 'Daily-rate contracts & remote/hybrid',
    color: THEME.orange,
    y: 815,
    items: ['TechJobs.ie · WorkRemotely.eu', 'Reperio · RealTime · Archer'],
  },
];

export const Scene2Sources: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const headerSpring = spring({frame: frame - 4, fps, config: {damping: 16}});
  const hubSpring = spring({frame: frame - 18, fps, config: {damping: 15}});
  const linkedinSpring = spring({frame: frame - 45, fps, config: {damping: 16}});

  return (
    <AbsoluteFill style={{color: THEME.text, fontFamily: THEME.sans}}>
      <Backdrop chapter="20 Active Sources" chapterIndex={2} totalChapters={7} />

      <div style={{position: 'absolute', inset: 0, padding: '112px 72px 54px'}}>
        {/* Section Title */}
        <div
          style={{
            opacity: headerSpring,
            transform: `translateY(${(1 - headerSpring) * 20}px)`,
            marginBottom: 24,
          }}
        >
          <div
            style={{
              fontFamily: THEME.mono,
              fontSize: 14,
              color: THEME.mint,
              letterSpacing: '0.12em',
            }}
          >
            01 // ZERO-KEY MULTI-PROVIDER AGGREGATION
          </div>
          <h2 style={{margin: '8px 0 0', fontSize: 48, fontWeight: 800, letterSpacing: '-0.03em'}}>
            20 Scrapers Stream into One Unified Engine
          </h2>
        </div>

        {/* SVG Animated Streams */}
        <svg
          width={1920}
          height={1080}
          style={{position: 'absolute', inset: 0, pointerEvents: 'none'}}
        >
          {PROVIDER_GROUPS.map((group, idx) => {
            const pathD = `M 710 ${group.y + 44} C 890 ${group.y + 44}, 920 560, 1110 560`;
            const pulseT = ((frame * 0.022 + idx * 0.25) % 1);
            const px = interpolate(pulseT, [0, 1], [710, 1110]);
            const py =
              Math.pow(1 - pulseT, 3) * (group.y + 44) +
              3 * Math.pow(1 - pulseT, 2) * pulseT * (group.y + 44) +
              3 * (1 - pulseT) * Math.pow(pulseT, 2) * 560 +
              Math.pow(pulseT, 3) * 560;

            return (
              <g key={group.title}>
                <path
                  d={pathD}
                  fill="none"
                  stroke={group.color}
                  strokeOpacity={0.28}
                  strokeWidth={2.5}
                  strokeDasharray="6 6"
                />
                <circle
                  cx={px}
                  cy={py}
                  r={6.5}
                  fill={group.color}
                  opacity={interpolate(frame, [20, 35], [0, 1], {extrapolateRight: 'clamp'})}
                />
              </g>
            );
          })}

          {/* LinkedIn dashed path running LAST */}
          <path
            d="M 1480 805 C 1480 735, 1360 725, 1360 660"
            fill="none"
            stroke={THEME.blue}
            strokeOpacity={0.45}
            strokeWidth={2.5}
            strokeDasharray="6 6"
          />
        </svg>

        {/* Left 4 Provider Cluster Cards */}
        {PROVIDER_GROUPS.map((group, idx) => {
          const cardSpring = spring({
            frame: frame - (10 + idx * 8),
            fps,
            config: {damping: 16},
          });

          return (
            <div
              key={group.title}
              style={{
                position: 'absolute',
                left: 72,
                top: group.y - 26,
                width: 638,
                padding: '16px 22px',
                borderRadius: 16,
                backgroundColor: THEME.panel,
                border: `1px solid ${THEME.border}`,
                boxShadow: '0 14px 36px rgba(0, 0, 0, 0.3)',
                transform: `translateX(${(1 - cardSpring) * -40}px)`,
                opacity: cardSpring,
              }}
            >
              <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
                <div style={{display: 'flex', alignItems: 'center', gap: 10}}>
                  <span
                    style={{
                      width: 10,
                      height: 10,
                      borderRadius: '50%',
                      backgroundColor: group.color,
                      boxShadow: `0 0 12px ${group.color}`,
                    }}
                  />
                  <span style={{fontSize: 21, fontWeight: 700}}>{group.title}</span>
                </div>
                <span style={{fontFamily: THEME.mono, fontSize: 12, color: THEME.muted}}>
                  {group.subtitle}
                </span>
              </div>
              <div style={{display: 'flex', flexWrap: 'wrap', gap: 8, marginTop: 12}}>
                {group.items.map((item) => (
                  <span
                    key={item}
                    style={{
                      padding: '5px 11px',
                      borderRadius: 8,
                      fontSize: 14,
                      backgroundColor: 'rgba(255, 255, 255, 0.04)',
                      border: `1px solid ${THEME.border}`,
                      color: THEME.soft,
                    }}
                  >
                    {item}
                  </span>
                ))}
              </div>
            </div>
          );
        })}

        {/* Central Hub Card */}
        <div
          style={{
            position: 'absolute',
            left: 1110,
            top: 390,
            width: 720,
            padding: '28px 32px',
            borderRadius: 22,
            backgroundColor: '#131929',
            border: `1.5px solid ${THEME.borderBright}`,
            boxShadow: '0 24px 64px rgba(0, 0, 0, 0.45), 0 0 42px rgba(134, 237, 202, 0.08)',
            transform: `scale(${0.92 + hubSpring * 0.08})`,
            opacity: hubSpring,
          }}
        >
          <div style={{fontFamily: THEME.mono, fontSize: 13, color: THEME.mint, letterSpacing: '0.1em'}}>
            ORCHESTRATOR // main.py
          </div>
          <div style={{fontSize: 32, fontWeight: 800, marginTop: 8}}>
            Unified Ingestion &amp; Rate-Limit Shield
          </div>

          <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14, marginTop: 22}}>
            {[
              {k: 'Concurrency', v: 'Parallel ATS ThreadPool (4 workers)'},
              {k: 'Hourly Throttling', v: 'source_sync_state prevents over-polling'},
              {k: 'Security Gate', v: 'DTD/XXE-safe XML + HTTP/HTTPS checks'},
              {k: 'Delivery Safety', v: 'Marks seen ONLY after Telegram ACK'},
            ].map((row) => (
              <div
                key={row.k}
                style={{
                  padding: '12px 14px',
                  borderRadius: 12,
                  backgroundColor: 'rgba(255,255,255,0.03)',
                  border: `1px solid ${THEME.border}`,
                }}
              >
                <div style={{fontFamily: THEME.mono, fontSize: 12, color: THEME.mint}}>{row.k}</div>
                <div style={{fontSize: 15, color: THEME.soft, marginTop: 4}}>{row.v}</div>
              </div>
            ))}
          </div>
        </div>

        {/* LinkedIn Runs Last Card */}
        <div
          style={{
            position: 'absolute',
            left: 1110,
            top: 760,
            width: 720,
            padding: '20px 26px',
            borderRadius: 18,
            backgroundColor: 'rgba(115, 185, 255, 0.09)',
            border: '1px solid rgba(115, 185, 255, 0.35)',
            transform: `translateY(${(1 - linkedinSpring) * 24}px)`,
            opacity: linkedinSpring,
          }}
        >
          <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
            <div style={{fontSize: 21, fontWeight: 700, color: THEME.blue}}>
              LinkedIn Guest API Runs LAST
            </div>
            <span
              style={{
                fontFamily: THEME.mono,
                fontSize: 12,
                padding: '4px 10px',
                borderRadius: 999,
                backgroundColor: 'rgba(115, 185, 255, 0.16)',
                color: THEME.blue,
              }}
            >
              6-SLOT CLOUD ROTATION
            </span>
          </div>
          <div style={{fontSize: 16, color: THEME.soft, marginTop: 8}}>
            2 compact boolean groups × 3 regions (Ireland · Europe · Worldwide). Local filters run
            before detail fetches so 429 backoff never delays faster APIs.
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
