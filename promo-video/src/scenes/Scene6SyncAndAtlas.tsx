import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {Backdrop} from '../components/Backdrop';
import {THEME} from '../theme';

const ATLAS_NODES = [
  {id: 'playwright', label: 'Playwright', level: 'required', x: 110, y: -55, z: 70},
  {id: 'python', label: 'Python', level: 'required', x: -125, y: -65, z: 50},
  {id: 'ci', label: 'CI/CD', level: 'required', x: 15, y: -135, z: -25},
  {id: 'api', label: 'API Testing', level: 'required', x: -145, y: 55, z: -45},
  {id: 'docker', label: 'Docker', level: 'preferred', x: 145, y: 75, z: -55},
  {id: 'sql', label: 'SQL', level: 'preferred', x: -35, y: 125, z: 65},
  {id: 'ja182', label: 'JA-182 · GR8 Tech', level: 'source', x: 80, y: 120, z: -85},
  {id: 'sdet', label: 'SDET / QA', level: 'source', x: -85, y: -115, z: -80},
];

const EDGES: [number, number][] = [
  [0, 1],
  [0, 2],
  [1, 3],
  [2, 4],
  [3, 5],
  [4, 6],
  [0, 6],
  [1, 7],
  [2, 7],
];

export const Scene6SyncAndAtlas: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const leftSpring = spring({frame: frame - 6, fps, config: {damping: 16}});
  const rightSpring = spring({frame: frame - 14, fps, config: {damping: 16}});

  const angle = frame * 0.025;
  const projected = ATLAS_NODES.map((n) => {
    const cosA = Math.cos(angle);
    const sinA = Math.sin(angle);
    const rx = n.x * cosA - n.z * sinA;
    const rz = n.x * sinA + n.z * cosA;
    const scale = 320 / (320 - rz);
    return {
      ...n,
      px: 280 + rx * scale,
      py: 185 + n.y * 0.85 * scale,
      scale,
      zOrder: rz,
    };
  });

  const stepProgress = interpolate(frame, [20, 130], [0, 3], {extrapolateRight: 'clamp'});

  return (
    <AbsoluteFill style={{color: THEME.text, fontFamily: THEME.sans}}>
      <Backdrop chapter="Gmail → Jira & 3D Atlas" chapterIndex={6} totalChapters={7} />

      <div
        style={{
          position: 'absolute',
          inset: 0,
          padding: '112px 72px 54px',
          display: 'grid',
          gridTemplateColumns: '1fr 1fr',
          gap: 38,
        }}
      >
        {/* Left Panel: Gmail -> Jira Sync */}
        <div
          style={{
            padding: '28px 30px',
            borderRadius: 22,
            backgroundColor: THEME.panel,
            border: `1px solid ${THEME.border}`,
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'space-between',
            opacity: leftSpring,
            transform: `translateY(${(1 - leftSpring) * 28}px)`,
          }}
        >
          <div>
            <div style={{fontFamily: THEME.mono, fontSize: 13, color: THEME.blue, letterSpacing: '0.12em'}}>
              05 // GMAIL → JIRA EVIDENCE SYNC
            </div>
            <h2 style={{margin: '8px 0 0', fontSize: 38, fontWeight: 800, letterSpacing: '-0.025em'}}>
              Replies &amp; Rejections Logged Automatically
            </h2>
            <p style={{fontSize: 18, color: THEME.soft, marginTop: 10, lineHeight: 1.45}}>
              Strict <code>gmail.readonly</code> OAuth classifies ATS receipts, LinkedIn InMail,
              and Djinni recruiter threads while dropping promotions &amp; digests.
            </p>
          </div>

          <div style={{display: 'flex', flexDirection: 'column', gap: 14, marginTop: 18}}>
            {[
              {
                title: '1. Gmail Read-Only Scan',
                detail: 'Bypass Promotions only for verified ATS receipts & LinkedIn updates',
                active: stepProgress >= 0.4,
              },
              {
                title: '2. Idempotent Jira Match (Project JA)',
                detail: 'Deduplicates by Gmail Message ID · Never guesses ambiguous employers',
                active: stepProgress >= 1.4,
              },
              {
                title: '3. Status Update + PDF Proof',
                detail: 'Attaches PDF evidence & direct Gmail thread link · Zero PII in logs',
                active: stepProgress >= 2.3,
              },
            ].map((step) => (
              <div
                key={step.title}
                style={{
                  padding: '16px 18px',
                  borderRadius: 14,
                  backgroundColor: step.active
                    ? 'rgba(134, 237, 202, 0.08)'
                    : 'rgba(255, 255, 255, 0.03)',
                  border: `1px solid ${step.active ? THEME.borderBright : THEME.border}`,
                }}
              >
                <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
                  <span style={{fontSize: 19, fontWeight: 700, color: step.active ? THEME.mint : THEME.text}}>
                    {step.title}
                  </span>
                  <span style={{fontFamily: THEME.mono, fontSize: 13, color: step.active ? THEME.mint : THEME.muted}}>
                    {step.active ? 'SYNCED ✓' : 'QUEUED'}
                  </span>
                </div>
                <div style={{fontSize: 15, color: THEME.soft, marginTop: 6}}>{step.detail}</div>
              </div>
            ))}
          </div>

          <div
            style={{
              marginTop: 18,
              padding: '14px 18px',
              borderRadius: 12,
              backgroundColor: '#0e1422',
              border: `1px solid ${THEME.border}`,
              fontFamily: THEME.mono,
              fontSize: 13,
              color: THEME.soft,
              display: 'flex',
              justifyContent: 'space-between',
            }}
          >
            <span>JA-182 · GR8 Tech (Manual QA)</span>
            <span style={{color: THEME.mint}}>PDF Attached · Gmail Thread Linked</span>
          </div>
        </div>

        {/* Right Panel: 3D QA Skills Atlas */}
        <div
          style={{
            padding: '28px 30px',
            borderRadius: 22,
            backgroundColor: THEME.panel,
            border: `1px solid ${THEME.borderBright}`,
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'space-between',
            opacity: rightSpring,
            transform: `translateY(${(1 - rightSpring) * 28}px)`,
          }}
        >
          <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start'}}>
            <div>
              <div style={{fontFamily: THEME.mono, fontSize: 13, color: THEME.mint, letterSpacing: '0.12em'}}>
                06 // 3D QA SKILLS ATLAS
              </div>
              <h2 style={{margin: '8px 0 0', fontSize: 38, fontWeight: 800, letterSpacing: '-0.025em'}}>
                Evidence-Backed Skill Graph
              </h2>
            </div>

            <div
              style={{
                padding: '10px 14px',
                borderRadius: 12,
                backgroundColor: 'rgba(134, 237, 202, 0.08)',
                border: `1px solid ${THEME.borderBright}`,
                fontFamily: THEME.mono,
                fontSize: 13,
                color: THEME.mint,
                textAlign: 'right',
              }}
            >
              <div>80 Vacancies</div>
              <div style={{color: THEME.soft, marginTop: 2}}>242 Requirements</div>
            </div>
          </div>

          {/* 3D Orbital Canvas Simulation */}
          <div
            style={{
              position: 'relative',
              height: 410,
              marginTop: 12,
              borderRadius: 18,
              backgroundColor: '#0e131e',
              border: `1px solid ${THEME.border}`,
              overflow: 'hidden',
            }}
          >
            <svg width={560} height={410} viewBox="0 0 560 410" style={{width: '100%', height: '100%'}}>
              {/* Center Halo */}
              <circle cx={280} cy={185} r={105} fill="none" stroke="rgba(134,237,202,0.12)" strokeDasharray="4 6" />
              <circle cx={280} cy={185} r={155} fill="none" stroke="rgba(169,154,255,0.1)" strokeDasharray="3 8" />

              {EDGES.map(([a, b], idx) => {
                const n1 = projected[a];
                const n2 = projected[b];
                return (
                  <line
                    key={idx}
                    x1={n1.px}
                    y1={n1.py}
                    x2={n2.px}
                    y2={n2.py}
                    stroke="rgba(190, 199, 224, 0.22)"
                    strokeWidth={1.6}
                  />
                );
              })}

              {[...projected]
                .sort((a, b) => a.zOrder - b.zOrder)
                .map((node) => {
                  const color =
                    node.level === 'required'
                      ? THEME.mint
                      : node.level === 'preferred'
                        ? THEME.violet
                        : THEME.blue;
                  const r = (node.level === 'required' ? 11 : 9) * node.scale;

                  return (
                    <g key={node.id}>
                      <circle cx={node.px} cy={node.py} r={r * 1.9} fill={color} fillOpacity={0.14} />
                      <circle cx={node.px} cy={node.py} r={r} fill={color} />
                      <text
                        x={node.px}
                        y={node.py + r + 16}
                        textAnchor="middle"
                        fill={THEME.text}
                        fontSize={12 * Math.max(0.85, node.scale)}
                        fontFamily={THEME.mono}
                      >
                        {node.label}
                      </text>
                    </g>
                  );
                })}
            </svg>

            <div
              style={{
                position: 'absolute',
                bottom: 14,
                left: 18,
                right: 18,
                display: 'flex',
                justifyContent: 'space-between',
                fontFamily: THEME.mono,
                fontSize: 12,
                color: THEME.muted,
              }}
            >
              <span>● Required (Mint) · ● Preferred (Violet) · ● Vacancy (Blue)</span>
              <span>Zoom 55%–500% · Interactive 3D</span>
            </div>
          </div>

          <div style={{fontSize: 15, color: THEME.soft, marginTop: 12}}>
            Deduplicates cross-posts via <code>dedupeKey</code> and links every requirement back to
            its public vacancy &amp; Jira reference.
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
