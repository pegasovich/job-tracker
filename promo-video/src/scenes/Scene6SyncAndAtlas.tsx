import React from 'react';
import {
  AbsoluteFill,
  Img,
  OffthreadVideo,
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

  const atlasZoom = interpolate(frame, [16, 280], [1.0, 1.09], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const atlasPanY = interpolate(frame, [16, 280], [0, -14], {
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
          padding: '112px 64px 50px',
          display: 'grid',
          gridTemplateColumns: '1fr 1fr',
          gap: 32,
        }}
      >
        {/* Left Panel: Real Jira Recording */}
        <div
          style={{
            padding: '24px 26px',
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
          <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start'}}>
            <div>
              <div style={{fontFamily: THEME.mono, fontSize: 13, color: THEME.blue, letterSpacing: '0.12em'}}>
                05 // GMAIL → JIRA EVIDENCE SYNC
              </div>
              <h2 style={{margin: '8px 0 0', fontSize: 34, fontWeight: 800, letterSpacing: '-0.025em'}}>
                Automated Jira Board &amp; PDF Proof
              </h2>
            </div>

            <div
              style={{
                padding: '8px 12px',
                borderRadius: 10,
                backgroundColor: 'rgba(115, 185, 255, 0.1)',
                border: '1px solid rgba(115, 185, 255, 0.35)',
                fontFamily: THEME.mono,
                fontSize: 12,
                color: THEME.blue,
                textAlign: 'right',
              }}
            >
              <div>gmail.readonly</div>
              <div style={{color: THEME.soft, marginTop: 2}}>Project JA</div>
            </div>
          </div>

          {/* Real Jira OBS Video Frame */}
          <div
            style={{
              position: 'relative',
              marginTop: 14,
              borderRadius: 16,
              backgroundColor: '#0a0d14',
              border: `1px solid ${THEME.border}`,
              overflow: 'hidden',
              flex: 1,
              display: 'flex',
              flexDirection: 'column',
            }}
          >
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
              <div style={{display: 'flex', alignItems: 'center', gap: 8}}>
                <span
                  style={{
                    width: 8,
                    height: 8,
                    borderRadius: '50%',
                    backgroundColor: THEME.blue,
                    boxShadow: `0 0 8px ${THEME.blue}`,
                  }}
                />
                <span style={{fontFamily: THEME.mono, fontSize: 12, color: THEME.soft}}>
                  Jira Project JA (OBS Capture)
                </span>
              </div>
              <span style={{fontFamily: THEME.mono, fontSize: 11, color: THEME.blue}}>
                gmail_jira_sync.py · 4x
              </span>
            </div>

            <div style={{position: 'relative', flex: 1, overflow: 'hidden', backgroundColor: '#0a0d14'}}>
              <OffthreadVideo
                src={staticFile('private/2026-12-01 13-43-46.mp4')}
                muted
                playbackRate={4.0}
                style={{
                  width: '100%',
                  height: '100%',
                  objectFit: 'contain',
                }}
              />
            </div>
          </div>

          <div style={{fontSize: 14.5, color: THEME.soft, marginTop: 12}}>
            Matches ATS receipts, LinkedIn InMail &amp; Djinni replies by Gmail Message ID and
            attaches PDF evidence.
          </div>
        </div>

        {/* Right Panel: Real Local 3D QA Skills Atlas */}
        <div
          style={{
            padding: '24px 26px',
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
              <h2 style={{margin: '8px 0 0', fontSize: 34, fontWeight: 800, letterSpacing: '-0.025em'}}>
                Evidence-Backed Skill Graph
              </h2>
            </div>

            <div
              style={{
                padding: '8px 12px',
                borderRadius: 10,
                backgroundColor: 'rgba(134, 237, 202, 0.08)',
                border: `1px solid ${THEME.borderBright}`,
                fontFamily: THEME.mono,
                fontSize: 12,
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
