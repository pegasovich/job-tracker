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
import {Backdrop} from '../components/Backdrop';
import {THEME} from '../theme';

export const Scene6SyncAndAtlas: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const leftSpring = spring({frame: frame - 6, fps, config: {damping: 16}});
  const rightSpring = spring({frame: frame - 14, fps, config: {damping: 16}});

  const stepProgress = interpolate(frame, [20, 130], [0, 3], {extrapolateRight: 'clamp'});
  const atlasZoom = interpolate(frame, [16, 220], [1.0, 1.09], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const atlasPanY = interpolate(frame, [16, 220], [0, -14], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <AbsoluteFill style={{color: THEME.text, fontFamily: THEME.sans}}>
      <Backdrop chapter="Gmail → Jira & 3D Atlas" chapterIndex={6} totalChapters={7} />

      <div
        style={{
          position: 'absolute',
          inset: 0,
          padding: '112px 72px 54px',
          display: 'grid',
          gridTemplateColumns: '0.92fr 1.08fr',
          gap: 36,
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
            <h2 style={{margin: '8px 0 0', fontSize: 36, fontWeight: 800, letterSpacing: '-0.025em'}}>
              Replies &amp; Rejections Logged Automatically
            </h2>
            <p style={{fontSize: 17, color: THEME.soft, marginTop: 10, lineHeight: 1.45}}>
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
                  padding: '15px 18px',
                  borderRadius: 14,
                  backgroundColor: step.active
                    ? 'rgba(134, 237, 202, 0.08)'
                    : 'rgba(255, 255, 255, 0.03)',
                  border: `1px solid ${step.active ? THEME.borderBright : THEME.border}`,
                }}
              >
                <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
                  <span style={{fontSize: 18, fontWeight: 700, color: step.active ? THEME.mint : THEME.text}}>
                    {step.title}
                  </span>
                  <span style={{fontFamily: THEME.mono, fontSize: 12.5, color: step.active ? THEME.mint : THEME.muted}}>
                    {step.active ? 'SYNCED ✓' : 'QUEUED'}
                  </span>
                </div>
                <div style={{fontSize: 14.5, color: THEME.soft, marginTop: 6}}>{step.detail}</div>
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

        {/* Right Panel: Real Local 3D QA Skills Atlas */}
        <div
          style={{
            padding: '26px 28px',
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
                06 // 3D QA SKILLS ATLAS (REAL LOCAL VIEW)
              </div>
              <h2 style={{margin: '8px 0 0', fontSize: 36, fontWeight: 800, letterSpacing: '-0.025em'}}>
                Evidence-Backed Skill Graph
              </h2>
            </div>

            <div
              style={{
                padding: '9px 14px',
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

          {/* Browser Frame with Real Screenshot of knowledge-base/index.html */}
          <div
            style={{
              position: 'relative',
              marginTop: 14,
              borderRadius: 16,
              backgroundColor: '#0e131e',
              border: `1px solid ${THEME.border}`,
              overflow: 'hidden',
              flex: 1,
              display: 'flex',
              flexDirection: 'column',
            }}
          >
            {/* Mini Browser Top Bar */}
            <div
              style={{
                height: 32,
                padding: '0 14px',
                backgroundColor: '#182032',
                borderBottom: `1px solid ${THEME.border}`,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                flexShrink: 0,
              }}
            >
              <div style={{display: 'flex', gap: 6}}>
                <span style={{width: 9, height: 9, borderRadius: '50%', backgroundColor: '#ff5f56'}} />
                <span style={{width: 9, height: 9, borderRadius: '50%', backgroundColor: '#ffbd2e'}} />
                <span style={{width: 9, height: 9, borderRadius: '50%', backgroundColor: '#27c93f'}} />
              </div>
              <span style={{fontFamily: THEME.mono, fontSize: 12, color: THEME.soft}}>
                127.0.0.1:8765 — knowledge-base/index.html
              </span>
              <span style={{fontFamily: THEME.mono, fontSize: 11, color: THEME.mint}}>
                LIVE 3D GRAPH
              </span>
            </div>

            <div style={{position: 'relative', flex: 1, overflow: 'hidden'}}>
              <Img
                src={staticFile('sources/skills-atlas.png')}
                style={{
                  width: '100%',
                  height: '100%',
                  objectFit: 'cover',
                  objectPosition: '50% 48%',
                  transform: `scale(${atlasZoom}) translateY(${atlasPanY}px)`,
                }}
              />
            </div>
          </div>

          <div style={{fontSize: 14.5, color: THEME.soft, marginTop: 12}}>
            Deduplicates cross-posts via <code>dedupeKey</code> and links every requirement back to
            its public vacancy &amp; Jira reference.
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
