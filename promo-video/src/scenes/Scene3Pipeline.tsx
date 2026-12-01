import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {Backdrop} from '../components/Backdrop';
import {THEME} from '../theme';

const GATES = [
  {
    code: 'L0',
    name: 'Title & Role Guard',
    rule: 'Accepts QA / SDET / Automation · Blocks Dev, DevOps, Pen-Test, SOX, Lab & A/B',
    color: THEME.blue,
    dropped: 'Penetration Tester · Scrum Master',
  },
  {
    code: 'L1',
    name: 'Geo & Workplace',
    rule: 'Allows Ireland / EU / EMEA / Worldwide + Co. Kerry Hybrid · Blocks US/UK/Latam/APAC',
    color: THEME.violet,
    dropped: 'Remote (US Persons Only) · Dublin Hybrid',
  },
  {
    code: 'L2',
    name: 'Language & Stop-Patterns',
    rule: 'English-only · Rejects Polish domestic (k/m), US pay tables & country residency locks',
    color: THEME.orange,
    dropped: 'Tester Manualny (k/m) · Based in Germany',
  },
  {
    code: 'L3',
    name: 'SQLite Idempotency',
    rule: 'jobs_seen.db INSERT OR IGNORE + Git merge_from() across 30-min cloud runs',
    color: THEME.mint,
    dropped: 'Already seen cross-post ID',
  },
];

const PACKETS = [
  {title: 'Senior SDET (Playwright)', source: 'Greenhouse', pass: true, gate: 4, start: 20},
  {title: 'Remote US QA (W2 Only)', source: 'Ashby', pass: false, gate: 1, start: 105},
  {title: 'Tester Manualny (k/m)', source: 'LinkedIn', pass: false, gate: 2, start: 190},
  {title: 'QA Automation Engineer', source: 'Djinni.co', pass: true, gate: 4, start: 275},
  {title: 'Penetration Tester', source: 'Remote OK', pass: false, gate: 0, start: 360},
  {title: 'Contract QA (€450/day)', source: 'Reperio IE', pass: true, gate: 4, start: 445},
];

export const Scene3Pipeline: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const f = frame * (30 / fps);
  const headerSpring = spring({frame: f - 4, fps: 30, config: {damping: 16}});

  const verifiedCount = PACKETS.filter((p) => p.pass && f > p.start + 95).length;
  const blockedCount = PACKETS.filter((p) => !p.pass && f > p.start + 35 + p.gate * 18).length;

  return (
    <AbsoluteFill style={{color: THEME.text, fontFamily: THEME.sans}}>
      <Backdrop chapter="Filtering Pipeline" chapterIndex={2} totalChapters={7} />

      <div style={{position: 'absolute', inset: 0, padding: '112px 72px 54px'}}>
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'flex-end',
            opacity: headerSpring,
            transform: `translateY(${(1 - headerSpring) * 20}px)`,
          }}
        >
          <div>
            <div style={{fontFamily: THEME.mono, fontSize: 14, color: THEME.mint, letterSpacing: '0.12em'}}>
              02 // MULTI-LEVEL QUALITY &amp; GEO FUNNEL
            </div>
            <h2 style={{margin: '8px 0 0', fontSize: 48, fontWeight: 800, letterSpacing: '-0.03em'}}>
              Zero Noise Reaches Your Inbox
            </h2>
          </div>

          <div style={{display: 'flex', gap: 16}}>
            <div
              style={{
                padding: '12px 20px',
                borderRadius: 14,
                backgroundColor: 'rgba(255, 129, 144, 0.1)',
                border: '1px solid rgba(255, 129, 144, 0.35)',
                fontFamily: THEME.mono,
              }}
            >
              <span style={{color: THEME.red, fontSize: 26, fontWeight: 800}}>{blockedCount}</span>
              <span style={{color: THEME.soft, fontSize: 14, marginLeft: 10}}>FILTERED OUT</span>
            </div>
            <div
              style={{
                padding: '12px 20px',
                borderRadius: 14,
                backgroundColor: 'rgba(134, 237, 202, 0.1)',
                border: `1px solid ${THEME.borderBright}`,
                fontFamily: THEME.mono,
              }}
            >
              <span style={{color: THEME.mint, fontSize: 26, fontWeight: 800}}>{verifiedCount}</span>
              <span style={{color: THEME.soft, fontSize: 14, marginLeft: 10}}>VERIFIED QA</span>
            </div>
          </div>
        </div>

        {/* 4 Pipeline Gate Columns */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(4, 1fr)',
            gap: 22,
            marginTop: 42,
          }}
        >
          {GATES.map((gate, idx) => {
            const cardSpring = spring({
              frame: f - (10 + idx * 8),
              fps: 30,
              config: {damping: 16},
            });

            return (
              <div
                key={gate.code}
                style={{
                  height: 360,
                  padding: '22px 22px',
                  borderRadius: 18,
                  backgroundColor: THEME.panel,
                  border: `1px solid ${THEME.border}`,
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                  transform: `translateY(${(1 - cardSpring) * 28}px)`,
                  opacity: cardSpring,
                }}
              >
                <div>
                  <div style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
                    <span
                      style={{
                        fontFamily: THEME.mono,
                        fontSize: 13,
                        fontWeight: 700,
                        padding: '5px 10px',
                        borderRadius: 8,
                        backgroundColor: 'rgba(255,255,255,0.06)',
                        color: gate.color,
                      }}
                    >
                      {gate.code}
                    </span>
                    <span style={{fontFamily: THEME.mono, fontSize: 12, color: THEME.muted}}>
                      STAGE {idx + 1} / 4
                    </span>
                  </div>
                  <div style={{fontSize: 25, fontWeight: 700, marginTop: 18}}>{gate.name}</div>
                  <div style={{fontSize: 16, lineHeight: 1.5, color: THEME.soft, marginTop: 12}}>
                    {gate.rule}
                  </div>
                </div>

                <div
                  style={{
                    padding: '10px 12px',
                    borderRadius: 10,
                    backgroundColor: 'rgba(255, 129, 144, 0.08)',
                    border: '1px solid rgba(255, 129, 144, 0.25)',
                    fontFamily: THEME.mono,
                    fontSize: 12,
                    color: THEME.red,
                  }}
                >
                  ✕ Drops: {gate.dropped}
                </div>
              </div>
            );
          })}
        </div>

        {/* Live Packet Track */}
        <div
          style={{
            position: 'relative',
            marginTop: 42,
            height: 290,
            borderRadius: 20,
            backgroundColor: 'rgba(18, 23, 38, 0.72)',
            border: `1px solid ${THEME.border}`,
            overflow: 'hidden',
            padding: '18px 24px',
          }}
        >
          <div style={{fontFamily: THEME.mono, fontSize: 12, color: THEME.muted, letterSpacing: '0.1em'}}>
            LIVE PIPELINE STREAM SIMULATION (LOCAL PRE-FILTER RUNS BEFORE LINKEDIN DETAIL FETCHES)
          </div>

          <div
            style={{
              position: 'absolute',
              left: 40,
              right: 40,
              top: 106,
              height: 2,
              background: `linear-gradient(90deg, ${THEME.blue}, ${THEME.violet}, ${THEME.orange}, ${THEME.mint})`,
              opacity: 0.45,
            }}
          />

          {PACKETS.map((pkt, i) => {
            const elapsed = f - pkt.start;
            if (elapsed < 0 || elapsed > 125) return null;

            const stopProgress = pkt.pass ? 1 : (pkt.gate + 0.5) / 4;
            const travel = interpolate(elapsed, [0, 95], [0, 1], {extrapolateRight: 'clamp'});
            const clampedTravel = Math.min(travel, stopProgress);
            const x = interpolate(clampedTravel, [0, 1], [36, 1460]);

            const isDropped = !pkt.pass && travel >= stopProgress;
            const dropElapsed = Math.max(0, elapsed - stopProgress * 95);
            const y = isDropped ? 74 + Math.min(125, dropElapsed * 6.5) : 74 + (i % 2) * 8;
            const opacity = isDropped
              ? interpolate(dropElapsed, [0, 22], [1, 0], {extrapolateRight: 'clamp'})
              : interpolate(elapsed, [0, 10, 105, 125], [0, 1, 1, 0], {
                  extrapolateRight: 'clamp',
                });

            return (
              <div
                key={pkt.title}
                style={{
                  position: 'absolute',
                  left: x,
                  top: y,
                  opacity,
                  padding: '10px 16px',
                  borderRadius: 12,
                  backgroundColor: isDropped
                    ? 'rgba(255, 129, 144, 0.16)'
                    : 'rgba(134, 237, 202, 0.14)',
                  border: `1px solid ${isDropped ? THEME.red : THEME.mint}`,
                  display: 'flex',
                  alignItems: 'center',
                  gap: 10,
                  whiteSpace: 'nowrap',
                  boxShadow: '0 8px 24px rgba(0,0,0,0.35)',
                }}
              >
                <span style={{fontFamily: THEME.mono, fontSize: 12, color: isDropped ? THEME.red : THEME.mint}}>
                  {isDropped ? '✕ BLOCKED' : pkt.source}
                </span>
                <span style={{fontSize: 16, fontWeight: 600, color: THEME.text}}>{pkt.title}</span>
              </div>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};
