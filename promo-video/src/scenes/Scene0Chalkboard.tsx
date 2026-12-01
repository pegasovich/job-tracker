import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';

const CHALK = {
  bgCenter: '#172b22',
  bgEdge: '#0b1612',
  frame: '#2c1d14',
  frameInner: '#463023',
  white: '#f2f5ee',
  soft: '#cfd8ce',
  mint: '#9ce8c7',
  blue: '#9cd0ff',
  amber: '#ffd296',
  violet: '#cbbaff',
  pink: '#ffadb8',
};

const CHALK_FONT = '"Segoe Print", "Bradley Hand", "Comic Sans MS", "Segoe UI", cursive, sans-serif';
const MONO_FONT = '"Cascadia Code", Consolas, monospace';

type ChalkBoxProps = {
  x: number;
  y: number;
  w: number;
  h: number;
  color: string;
  startFrame: number;
  title: string;
  lines: string[];
  badge?: string;
};

const ChalkBox: React.FC<ChalkBoxProps> = ({
  x,
  y,
  w,
  h,
  color,
  startFrame,
  title,
  lines,
  badge,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const perimeter = 2 * (w + h);
  const strokeProgress = interpolate(frame, [startFrame, startFrame + 24], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const textSpring = spring({
    frame: frame - (startFrame + 10),
    fps,
    config: {damping: 16},
  });

  return (
    <g>
      {/* Hand-drawn chalk rectangle */}
      <rect
        x={x}
        y={y}
        width={w}
        height={h}
        rx={14}
        fill="rgba(255, 255, 255, 0.025)"
        stroke={color}
        strokeWidth={2.6}
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeDasharray={perimeter}
        strokeDashoffset={perimeter * (1 - strokeProgress)}
        filter="url(#chalk-rough)"
      />

      {/* Content */}
      <foreignObject x={x + 16} y={y + 12} width={w - 32} height={h - 24}>
        <div
          style={{
            opacity: textSpring,
            transform: `translateY(${(1 - textSpring) * 8}px)`,
            color: CHALK.white,
            fontFamily: CHALK_FONT,
          }}
        >
          <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
            <span style={{fontSize: 20, fontWeight: 700, color}}>{title}</span>
            {badge && (
              <span
                style={{
                  fontFamily: MONO_FONT,
                  fontSize: 12,
                  padding: '2px 8px',
                  borderRadius: 6,
                  border: `1px dashed ${color}`,
                  color,
                }}
              >
                {badge}
              </span>
            )}
          </div>
          <div
            style={{
              marginTop: 8,
              display: 'flex',
              flexDirection: 'column',
              gap: 4,
              fontSize: 15.5,
              lineHeight: 1.35,
              color: CHALK.soft,
            }}
          >
            {lines.map((line) => (
              <div key={line}>• {line}</div>
            ))}
          </div>
        </div>
      </foreignObject>
    </g>
  );
};

type ChalkArrowProps = {
  d: string;
  length: number;
  startFrame: number;
  color?: string;
};

const ChalkArrow: React.FC<ChalkArrowProps> = ({
  d,
  length,
  startFrame,
  color = CHALK.white,
}) => {
  const frame = useCurrentFrame();
  const progress = interpolate(frame, [startFrame, startFrame + 16], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const headOpacity = interpolate(frame, [startFrame + 12, startFrame + 18], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <g>
      <path
        d={d}
        fill="none"
        stroke={color}
        strokeWidth={2.5}
        strokeLinecap="round"
        strokeDasharray={length}
        strokeDashoffset={length * (1 - progress)}
        markerEnd={headOpacity > 0.2 ? 'url(#chalk-arrow)' : undefined}
        filter="url(#chalk-rough)"
      />
    </g>
  );
};

export const Scene0Chalkboard: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const titleOpacity = interpolate(frame, [0, 16], [0, 1], {extrapolateRight: 'clamp'});
  const underlineProgress = interpolate(frame, [8, 32], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const sealSpring = spring({frame: frame - 195, fps, config: {damping: 14}});

  return (
    <AbsoluteFill
      style={{
        backgroundColor: CHALK.frame,
        padding: 18,
      }}
    >
      {/* Chalkboard surface */}
      <div
        style={{
          position: 'relative',
          width: '100%',
          height: '100%',
          borderRadius: 12,
          border: `3px solid ${CHALK.frameInner}`,
          background: `radial-gradient(ellipse at 50% 42%, ${CHALK.bgCenter} 0%, ${CHALK.bgEdge} 88%)`,
          boxShadow: 'inset 0 0 90px rgba(0, 0, 0, 0.55)',
          overflow: 'hidden',
        }}
      >
        {/* Subtle chalk dust smudges */}
        <div
          style={{
            position: 'absolute',
            inset: 0,
            backgroundImage:
              'radial-gradient(circle at 22% 28%, rgba(255,255,255,0.045), transparent 28%), radial-gradient(circle at 74% 66%, rgba(255,255,255,0.04), transparent 32%), radial-gradient(circle at 48% 82%, rgba(156,232,199,0.035), transparent 26%)',
            pointerEvents: 'none',
          }}
        />

        {/* Top Chalk Header */}
        <div
          style={{
            position: 'absolute',
            top: 30,
            left: 56,
            right: 56,
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            opacity: titleOpacity,
          }}
        >
          <div>
            <div
              style={{
                fontFamily: CHALK_FONT,
                fontSize: 38,
                fontWeight: 700,
                color: CHALK.white,
                letterSpacing: '0.01em',
              }}
            >
              QA / SDET Job Tracker — Complete System Workflow
            </div>
            <svg width={820} height={14} style={{display: 'block', marginTop: 2}}>
              <path
                d="M 2 6 Q 210 11, 415 5 T 810 7"
                fill="none"
                stroke={CHALK.mint}
                strokeWidth={3}
                strokeLinecap="round"
                strokeDasharray={820}
                strokeDashoffset={820 * (1 - underlineProgress)}
              />
            </svg>
          </div>

          <div
            style={{
              fontFamily: CHALK_FONT,
              fontSize: 18,
              color: CHALK.amber,
              border: `1.5px dashed ${CHALK.amber}`,
              padding: '6px 16px',
              borderRadius: 12,
              transform: 'rotate(-1.5deg)',
            }}
          >
            Architecture Blueprint
          </div>
        </div>

        {/* Chalk SVG Diagram */}
        <svg width={1884} height={1044} style={{position: 'absolute', inset: 0}}>
          <defs>
            <filter id="chalk-rough" x="-5%" y="-5%" width="110%" height="110%">
              <feTurbulence type="fractalNoise" baseFrequency="0.6" numOctaves="2" result="noise" />
              <feDisplacementMap in="SourceGraphic" in2="noise" scale="1.4" />
            </filter>
            <marker
              id="chalk-arrow"
              markerWidth="10"
              markerHeight="10"
              refX="8"
              refY="5"
              orient="auto"
            >
              <path d="M 1 1 L 9 5 L 1 9" fill="none" stroke={CHALK.white} strokeWidth="2" />
            </marker>
          </defs>

          {/* 1. Sources */}
          <ChalkBox
            x={54}
            y={145}
            w={390}
            h={275}
            color={CHALK.blue}
            startFrame={16}
            title="1. 20 Job Sources"
            badge="INGEST"
            lines={[
              'Direct ATS: Greenhouse, Lever, Ashby, Workable, SmartRecruiters',
              'Portals: Djinni, DOU, Arbeitnow',
              'Remote: Himalayas, Remotive, WWR, Jobicy, Remote OK, Working Nomads',
              'Ireland: TechJobs.ie, WorkRemotely.eu, Reperio, RealTime, Archer',
              'LinkedIn Guest API runs LAST (6-slot rotation)',
            ]}
          />

          {/* 2. Filtering Funnel */}
          <ChalkBox
            x={54}
            y={470}
            w={390}
            h={255}
            color={CHALK.amber}
            startFrame={52}
            title="2. 4-Stage Filter Funnel"
            badge="ZERO NOISE"
            lines={[
              'L0: Strict QA/SDET title guard (no DevOps/PenTest/SOX)',
              'L1: Ireland / EU / Worldwide + Co. Kerry hybrid only',
              'L2: English-only (blocks PL domestic & US pay tables)',
              'L3: SQLite deduplication (jobs_seen.db)',
            ]}
          />

          <ChalkArrow d="M 248 424 L 248 464" length={45} startFrame={46} color={CHALK.blue} />

          {/* 3. Telegram Alerts */}
          <ChalkBox
            x={540}
            y={145}
            w={410}
            h={190}
            color={CHALK.mint}
            startFrame={88}
            title="3. Telegram Bot Alerts"
            badge="INSTANT"
            lines={[
              'HTML cards with provider badges & salary/day-rate',
              'Easy Apply screening reminder for LinkedIn',
              'Marks job seen ONLY after Telegram ACK',
            ]}
          />

          {/* 4. Chrome Extension */}
          <ChalkBox
            x={540}
            y={380}
            w={410}
            h={210}
            color={CHALK.violet}
            startFrame={112}
            title="4. Chrome Extension (MV3)"
            badge="GEMINI AI"
            lines={[
              'Injected AI buttons on DOU, Djinni, LinkedIn & ATS',
              'Truthful cover letters & screening answers',
              'Deterministic GitHub links + cross-frame autofill (never auto-submits)',
            ]}
          />

          {/* 5. Gmail -> Jira */}
          <ChalkBox
            x={540}
            y={635}
            w={410}
            h={215}
            color={CHALK.pink}
            startFrame={136}
            title="5. Gmail → Jira Sync"
            badge="EVIDENCE"
            lines={[
              'gmail.readonly OAuth (filters ads & digests)',
              'Matches ATS receipts, InMail & Djinni replies',
              'Updates Jira JA status + attaches PDF proof',
            ]}
          />

          {/* Arrows from Filter to Outputs */}
          <ChalkArrow
            d="M 448 540 C 495 540, 495 240, 534 240"
            length={360}
            startFrame={82}
            color={CHALK.mint}
          />
          <ChalkArrow
            d="M 448 585 C 495 585, 495 485, 534 485"
            length={160}
            startFrame={106}
            color={CHALK.violet}
          />
          <ChalkArrow
            d="M 448 645 C 495 645, 495 740, 534 740"
            length={170}
            startFrame={130}
            color={CHALK.pink}
          />

          {/* 6. 3D Skills Atlas */}
          <ChalkBox
            x={1055}
            y={165}
            w={405}
            h={245}
            color={CHALK.mint}
            startFrame={160}
            title="6. 3D QA Skills Atlas"
            badge="KNOWLEDGE"
            lines={[
              'Extracts requirements from ads & Jira JA cards',
              '80 vacancies · 242 normalized skills in graph.json',
              'Interactive 3D viewer with source evidence & zoom',
            ]}
          />

          {/* 7. Cloud Cron & CI */}
          <ChalkBox
            x={1055}
            y={465}
            w={405}
            h={260}
            color={CHALK.blue}
            startFrame={178}
            title="7. 24/7 Cloud & Tests"
            badge="CI / CD"
            lines={[
              'tracker_cron.yml runs every ~30 min via dispatch',
              'Git-persisted SQLite via safe merge_from()',
              'tests.yml quality gate: 451 Pytest + 17 Node tests',
            ]}
          />

          {/* Right Summary / Live Next Callout */}
          <ChalkBox
            x={1495}
            y={285}
            w={335}
            h={310}
            color={CHALK.amber}
            startFrame={192}
            title="Result for Candidate"
            lines={[
              'Zero fake-remote spam',
              'Fast alerts & AI drafting',
              'Full Jira audit trail',
              'Live market skill map',
            ]}
          />

          {/* Connecting arrows to Atlas, Cloud, Result */}
          <ChalkArrow
            d="M 954 245 L 1049 245"
            length={100}
            startFrame={154}
            color={CHALK.mint}
          />
          <ChalkArrow
            d="M 954 715 C 1005 715, 1005 330, 1049 330"
            length={430}
            startFrame={166}
            color={CHALK.pink}
          />
          <ChalkArrow
            d="M 954 575 L 1049 575"
            length={100}
            startFrame={174}
            color={CHALK.blue}
          />
          <ChalkArrow
            d="M 1464 310 L 1490 365"
            length={75}
            startFrame={190}
            color={CHALK.amber}
          />
          <ChalkArrow
            d="M 1464 565 L 1490 505"
            length={75}
            startFrame={194}
            color={CHALK.amber}
          />
        </svg>

        {/* Bottom Chalk Callout + Transition Cue */}
        <div
          style={{
            position: 'absolute',
            bottom: 36,
            left: 56,
            right: 56,
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
          }}
        >
          <div
            style={{
              fontFamily: CHALK_FONT,
              fontSize: 20,
              color: CHALK.soft,
              opacity: sealSpring,
            }}
          >
            Next up: watch live tracking scan all 20 sources →
          </div>

          <div
            style={{
              fontFamily: CHALK_FONT,
              fontSize: 22,
              fontWeight: 700,
              color: CHALK.mint,
              border: `2px solid ${CHALK.mint}`,
              padding: '8px 22px',
              borderRadius: 999,
              opacity: sealSpring,
              transform: `scale(${0.9 + sealSpring * 0.1}) rotate(-1deg)`,
            }}
          >
            100% Automated End-to-End ✓
          </div>
        </div>

        {/* Chalk ledge sticks */}
        <div
          style={{
            position: 'absolute',
            bottom: 0,
            left: 140,
            width: 68,
            height: 7,
            borderRadius: '4px 4px 0 0',
            backgroundColor: '#ecefe6',
            opacity: 0.8,
          }}
        />
        <div
          style={{
            position: 'absolute',
            bottom: 0,
            left: 222,
            width: 52,
            height: 7,
            borderRadius: '4px 4px 0 0',
            backgroundColor: CHALK.mint,
            opacity: 0.85,
          }}
        />
      </div>
    </AbsoluteFill>
  );
};
