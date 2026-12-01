import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {Backdrop} from '../components/Backdrop';
import {THEME} from '../theme';

const GENERATED_ANSWER =
  'In my Playwright & Python QA automation framework, I built end-to-end API/UI checks, SQLite idempotency tests, and CI quality gates across 450+ automated test cases.';

export const Scene5Extension: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const browserSpring = spring({frame: frame - 6, fps, config: {damping: 16}});
  const rightSpring = spring({frame: frame - 14, fps, config: {damping: 16}});

  // Cursor clicks AI button around frame 58, then Universal Autofill around frame 135
  const cursorX = interpolate(
    frame,
    [15, 52, 66, 128, 145],
    [180, 320, 320, 860, 860],
    {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'},
  );
  const cursorY = interpolate(
    frame,
    [15, 52, 66, 128, 145],
    [520, 372, 372, 232, 232],
    {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'},
  );

  const charsShown = Math.floor(
    interpolate(frame, [62, 132], [0, GENERATED_ANSWER.length], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    }),
  );
  const autofillDone = frame >= 145;

  return (
    <AbsoluteFill style={{color: THEME.text, fontFamily: THEME.sans}}>
      <Backdrop chapter="Chrome Extension (MV3)" chapterIndex={5} totalChapters={7} />

      <div
        style={{
          position: 'absolute',
          inset: 0,
          padding: '116px 72px 54px',
          display: 'grid',
          gridTemplateColumns: '1.32fr 0.88fr',
          gap: 48,
          alignItems: 'center',
        }}
      >
        {/* Left Browser Window Mockup */}
        <div
          style={{
            position: 'relative',
            borderRadius: 22,
            backgroundColor: '#121827',
            border: `1px solid ${THEME.borderBright}`,
            boxShadow: '0 28px 80px rgba(0, 0, 0, 0.55)',
            overflow: 'hidden',
            transform: `translateY(${(1 - browserSpring) * 32}px)`,
            opacity: browserSpring,
          }}
        >
          {/* Browser Chrome */}
          <div
            style={{
              padding: '14px 20px',
              backgroundColor: '#1a2234',
              borderBottom: `1px solid ${THEME.border}`,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
            }}
          >
            <div style={{display: 'flex', gap: 8}}>
              <span style={{width: 11, height: 11, borderRadius: '50%', backgroundColor: '#ff5f56'}} />
              <span style={{width: 11, height: 11, borderRadius: '50%', backgroundColor: '#ffbd2e'}} />
              <span style={{width: 11, height: 11, borderRadius: '50%', backgroundColor: '#27c93f'}} />
            </div>

            <div
              style={{
                padding: '6px 18px',
                borderRadius: 8,
                backgroundColor: '#0e1422',
                border: `1px solid ${THEME.border}`,
                fontFamily: THEME.mono,
                fontSize: 13,
                color: THEME.soft,
              }}
            >
              djinni.co / jobs / senior-sdet-remote-eu
            </div>

            <div
              style={{
                padding: '7px 14px',
                borderRadius: 10,
                background: autofillDone
                  ? 'linear-gradient(135deg, #22c55e, #16a34a)'
                  : 'linear-gradient(135deg, #6366f1, #a855f7)',
                fontSize: 13,
                fontWeight: 700,
                color: '#fff',
                boxShadow: autofillDone ? '0 0 24px rgba(34, 197, 94, 0.45)' : 'none',
              }}
            >
              {autofillDone ? '✓ Autofilled Frames' : '⚡ Universal Autofill'}
            </div>
          </div>

          {/* Form Content */}
          <div style={{padding: 28, display: 'flex', flexDirection: 'column', gap: 18}}>
            <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16}}>
              {[
                {label: 'First & Last Name', value: 'Verified Candidate Profile'},
                {label: 'Location & Work Rights', value: 'Cahersiveen, Co. Kerry · Ireland / EU'},
              ].map((field) => (
                <div
                  key={field.label}
                  style={{
                    padding: '12px 14px',
                    borderRadius: 12,
                    backgroundColor: '#0d121d',
                    border: `1px solid ${autofillDone ? 'rgba(34, 197, 94, 0.55)' : THEME.border}`,
                  }}
                >
                  <div style={{fontSize: 12, color: THEME.muted}}>{field.label}</div>
                  <div
                    style={{
                      fontSize: 16,
                      fontWeight: 600,
                      marginTop: 5,
                      color: autofillDone ? THEME.mint : 'rgba(141, 149, 170, 0.35)',
                    }}
                  >
                    {autofillDone ? field.value : 'Waiting for user trigger...'}
                  </div>
                </div>
              ))}
            </div>

            {/* Recruiter Screening Question + Injected Toolbar */}
            <div
              style={{
                padding: '18px 20px',
                borderRadius: 16,
                backgroundColor: '#0d121d',
                border: `1px solid ${THEME.border}`,
              }}
            >
              <div style={{fontSize: 15, fontWeight: 600, color: THEME.soft}}>
                Recruiter Question (#answer_text_1042): &ldquo;Which automated tests did you
                personally write?&rdquo;
              </div>

              {/* Injected Toolbar */}
              <div style={{display: 'flex', gap: 10, marginTop: 14, marginBottom: 14}}>
                <div
                  style={{
                    padding: '8px 14px',
                    borderRadius: 9,
                    background: 'linear-gradient(135deg, #6366f1, #a855f7)',
                    fontSize: 13,
                    fontWeight: 700,
                    color: '#fff',
                    boxShadow:
                      frame >= 52 && frame <= 72 ? '0 0 24px rgba(168, 85, 247, 0.65)' : 'none',
                  }}
                >
                  ✨ AI Screening Answer (Gemini)
                </div>
                <div
                  style={{
                    padding: '8px 14px',
                    borderRadius: 9,
                    backgroundColor: 'rgba(255,255,255,0.05)',
                    border: `1px solid ${THEME.border}`,
                    fontSize: 13,
                    color: THEME.soft,
                  }}
                >
                  🔗 Work Sample Link (Deterministic)
                </div>
              </div>

              {/* Textarea */}
              <div
                style={{
                  minHeight: 112,
                  padding: '14px 16px',
                  borderRadius: 12,
                  backgroundColor: '#141c2c',
                  border: `1px solid ${charsShown > 0 ? THEME.borderBright : THEME.border}`,
                  fontSize: 17,
                  lineHeight: 1.5,
                  color: THEME.text,
                }}
              >
                {charsShown > 0 ? (
                  <>
                    {GENERATED_ANSWER.slice(0, charsShown)}
                    {charsShown < GENERATED_ANSWER.length && (
                      <span style={{color: THEME.mint}}>|</span>
                    )}
                  </>
                ) : (
                  <span style={{color: THEME.muted}}>Click AI assistant to draft truthful answer…</span>
                )}
              </div>
            </div>

            <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
              <span style={{fontFamily: THEME.mono, fontSize: 12, color: THEME.muted}}>
                SAFETY INVARIANT: User-triggered only · NEVER auto-submits forms
              </span>
              <span
                style={{
                  padding: '9px 18px',
                  borderRadius: 10,
                  backgroundColor: 'rgba(134, 237, 202, 0.14)',
                  border: `1px solid ${THEME.borderBright}`,
                  fontSize: 14,
                  fontWeight: 700,
                  color: THEME.mint,
                }}
              >
                Ready for Human Review ✓
              </span>
            </div>
          </div>

          {/* Animated Cursor */}
          <div
            style={{
              position: 'absolute',
              left: cursorX,
              top: cursorY,
              width: 24,
              height: 24,
              pointerEvents: 'none',
              transform: 'translate(-4px, -4px)',
            }}
          >
            <svg width="26" height="26" viewBox="0 0 24 24" fill="none">
              <path
                d="M4 3L19 12L11 14L8 21L4 3Z"
                fill="#ffffff"
                stroke="#0f172a"
                strokeWidth="1.8"
              />
            </svg>
          </div>
        </div>

        {/* Right Feature List */}
        <div
          style={{
            opacity: rightSpring,
            transform: `translateY(${(1 - rightSpring) * 24}px)`,
          }}
        >
          <div style={{fontFamily: THEME.mono, fontSize: 14, color: THEME.violet, letterSpacing: '0.12em'}}>
            04 // CHROME EXTENSION (MANIFEST V3)
          </div>
          <h2 style={{margin: '10px 0 0', fontSize: 48, fontWeight: 800, lineHeight: 1.08, letterSpacing: '-0.03em'}}>
            Truthful AI Apply &amp; Frame-Aware Autofill
          </h2>
          <p style={{fontSize: 20, lineHeight: 1.5, color: THEME.soft, marginTop: 18}}>
            Injects directly into DOU, Djinni, LinkedIn, and ATS forms without touching sensitive
            auto-submit buttons.
          </p>

          <div style={{display: 'flex', flexDirection: 'column', gap: 14, marginTop: 28}}>
            {[
              {title: 'Gemini Cover Letters & Screening', desc: 'Grounded strictly in your saved candidate profile — zero hallucinated stacks.'},
              {title: 'Deterministic Portfolio Links', desc: 'Builds verified GitHub / job-tracker links locally without guessing URLs.'},
              {title: 'Cross-Frame Contact Autofill', desc: 'Fills active tab & accessible child iframes; fixes prefilled name mismatches.'},
            ].map((item) => (
              <div
                key={item.title}
                style={{
                  padding: '16px 18px',
                  borderRadius: 14,
                  backgroundColor: THEME.panel,
                  border: `1px solid ${THEME.border}`,
                }}
              >
                <div style={{fontSize: 18, fontWeight: 700, color: THEME.mint}}>{item.title}</div>
                <div style={{fontSize: 15, color: THEME.soft, marginTop: 4}}>{item.desc}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
