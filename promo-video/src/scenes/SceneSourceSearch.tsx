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

type SourceItem = {
  id: string;
  name: string;
  kind: 'screenshot' | 'api';
  image?: string;
  imageStyle?: React.CSSProperties;
  endpoint: string;
  query: string;
  tag: string;
  color: string;
};

const SOURCES: SourceItem[] = [
  {
    id: 'linkedin',
    name: 'LinkedIn',
    kind: 'screenshot',
    image: 'sources/linkedin.png',
    imageStyle: {
      objectFit: 'contain',
      objectPosition: 'center center',
      backgroundColor: '#ffffff',
    },
    endpoint: 'linkedin.com/jobs-guest/jobs/api/...',
    query: 'Ireland / EU / Worldwide · Runs Last',
    tag: 'GLOBAL #1',
    color: THEME.blue,
  },
  {
    id: 'reperio',
    name: 'Reperio',
    kind: 'screenshot',
    image: 'sources/reperio.png',
    endpoint: 'reperiohumancapital.com/jobs-search',
    query: 'Irish IT Contracts & QA Roles',
    tag: 'IE AGENCY',
    color: THEME.orange,
  },
  {
    id: 'realtime',
    name: 'RealTime',
    kind: 'screenshot',
    image: 'sources/realtime.png',
    endpoint: 'realtime.jobs/jm-ajax/get_listings/',
    query: 'Ireland Tech & SDET Recruitment',
    tag: 'IE AGENCY',
    color: THEME.orange,
  },
  {
    id: 'archer',
    name: 'Archer',
    kind: 'screenshot',
    image: 'sources/archer.png',
    endpoint: 'archer.ie/?feed=job_feed',
    query: 'Dublin / Ireland QA & Testing',
    tag: 'IE AGENCY',
    color: THEME.orange,
  },
  {
    id: 'techjobs_ie',
    name: 'TechJobs.ie',
    kind: 'screenshot',
    image: 'sources/techjobs_ie.png',
    endpoint: 'techjobs.ie/jobs/qa-engineer-jobs-ireland',
    query: 'Ireland QA & SDET Board',
    tag: 'IRELAND',
    color: THEME.orange,
  },
  {
    id: 'workremotely_eu',
    name: 'WorkRemotely.eu',
    kind: 'screenshot',
    image: 'sources/workremotely_eu.png',
    endpoint: 'workremotely.eu/remote-jobs/ireland',
    query: 'Ireland Remote & Contractor Feed',
    tag: 'IRELAND',
    color: THEME.orange,
  },
  {
    id: 'greenhouse',
    name: 'Greenhouse',
    kind: 'screenshot',
    image: 'sources/greenhouse.png',
    endpoint: 'boards-api.greenhouse.io/v1/boards/*',
    query: 'Dublin Hubs: Intercom, Toast, Datadog',
    tag: 'ATS · IE/EU',
    color: THEME.mint,
  },
  {
    id: 'workable',
    name: 'Workable',
    kind: 'api',
    endpoint: 'apply.workable.com/api/v1/widget/*',
    query: 'Zyte (Cork), TEKenable, Winthrop IE',
    tag: 'ATS · IE/EU',
    color: THEME.mint,
  },
  {
    id: 'smartrecruiters',
    name: 'SmartRecruiters',
    kind: 'api',
    endpoint: 'api.smartrecruiters.com/v1/companies/*',
    query: 'Wise, Experian, DeliveryHero',
    tag: 'ATS · EMEA',
    color: THEME.mint,
  },
  {
    id: 'ashby',
    name: 'Ashby',
    kind: 'screenshot',
    image: 'sources/ashby.png',
    endpoint: 'api.ashbyhq.com/posting-api/job-board/*',
    query: 'Linear, Notion, OpenAI, Cursor',
    tag: 'ATS',
    color: THEME.mint,
  },
  {
    id: 'lever',
    name: 'Lever',
    kind: 'screenshot',
    image: 'sources/lever.png',
    endpoint: 'api.lever.co/v0/postings/*',
    query: 'Spotify, Palantir, SonarSource',
    tag: 'ATS',
    color: THEME.mint,
  },
  {
    id: 'remotive',
    name: 'Remotive',
    kind: 'screenshot',
    image: 'sources/remotive.png',
    endpoint: 'remotive.com/api/remote-jobs?category=qa',
    query: '100% Remote QA Category',
    tag: 'REMOTE',
    color: THEME.violet,
  },
  {
    id: 'jobicy',
    name: 'Jobicy',
    kind: 'screenshot',
    image: 'sources/jobicy.png',
    endpoint: 'jobicy.com/api/jobs?tag=QA,SDET',
    query: 'Europe & Ireland Remote',
    tag: 'REMOTE',
    color: THEME.violet,
  },
  {
    id: 'arbeitnow',
    name: 'Arbeitnow',
    kind: 'api',
    endpoint: 'arbeitnow.com/api/job-board-api',
    query: 'EU & Remote · English Filter',
    tag: 'REST API',
    color: THEME.blue,
  },
  {
    id: 'weworkremotely',
    name: 'WeWorkRemotely',
    kind: 'api',
    endpoint: 'weworkremotely.com/remote-jobs.rss',
    query: 'XML RSS Stream · Global',
    tag: 'RSS',
    color: THEME.violet,
  },
  {
    id: 'himalayas',
    name: 'Himalayas',
    kind: 'api',
    endpoint: 'himalayas.app/jobs/api',
    query: 'UTC-2..+4 EMEA / IE Overlap',
    tag: 'REST API',
    color: THEME.violet,
  },
  {
    id: 'remoteok',
    name: 'Remote OK',
    kind: 'api',
    endpoint: 'remoteok.com/api?tag=qa,sdet',
    query: 'Worldwide Remote JSON',
    tag: 'JSON',
    color: THEME.violet,
  },
  {
    id: 'workingnomads',
    name: 'Working Nomads',
    kind: 'api',
    endpoint: 'workingnomads.com/api/exposed_jobs/',
    query: 'CET / Global Remote JSON',
    tag: 'JSON',
    color: THEME.violet,
  },
  {
    id: 'djinni',
    name: 'Djinni.co',
    kind: 'screenshot',
    image: 'sources/djinni.png',
    endpoint: 'djinni.co/jobs/?primary_keyword=QA',
    query: 'JSON-LD · IE / EU Remote',
    tag: 'PORTAL',
    color: THEME.green,
  },
  {
    id: 'dou',
    name: 'DOU.ua',
    kind: 'screenshot',
    image: 'sources/dou.png',
    endpoint: 'jobs.dou.ua/vacancies/feeds/?category=QA',
    query: 'RSS · Remote & B2B',
    tag: 'RSS',
    color: THEME.orange,
  },
];

export const SceneSourceSearch: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const f = frame * (30 / fps);

  const headerSpring = spring({frame: f - 4, fps: 30, config: {damping: 16}});

  // Sweep active spotlight across all 20 sources from frame 24 to 645 (30fps-normalized)
  const sweepFloat = interpolate(f, [24, 645], [0, SOURCES.length - 0.01], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const activeIndex = Math.min(SOURCES.length - 1, Math.floor(sweepFloat));
  const activeSource = SOURCES[activeIndex];
  const scannedCount = f < 24 ? 0 : Math.min(SOURCES.length, activeIndex + 1);

  return (
    <AbsoluteFill style={{color: THEME.text, fontFamily: THEME.sans}}>
      <Backdrop chapter="Live Source Tracking" chapterIndex={1} totalChapters={7} />

      <div style={{position: 'absolute', inset: 0, padding: '94px 56px 36px'}}>
        {/* Header + Live Search Ticker */}
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            opacity: headerSpring,
            transform: `translateY(${(1 - headerSpring) * 18}px)`,
            marginBottom: 16,
          }}
        >
          <div>
            <div style={{fontFamily: THEME.mono, fontSize: 13, color: THEME.mint, letterSpacing: '0.12em'}}>
              STEP 01 // IRELAND-FIRST &amp; GLOBAL QA TRACKING
            </div>
            <h2 style={{margin: '4px 0 0', fontSize: 40, fontWeight: 800, letterSpacing: '-0.03em'}}>
              Scanning All 20 Target Sources in Real Time
            </h2>
          </div>

          {/* Live Query Status Pill */}
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 16,
              padding: '12px 20px',
              borderRadius: 14,
              backgroundColor: THEME.panel,
              border: `1px solid ${THEME.borderBright}`,
              minWidth: 580,
              justifyContent: 'space-between',
            }}
          >
            <div>
              <div style={{fontFamily: THEME.mono, fontSize: 11, color: THEME.mint}}>
                ACTIVE QUERY → {activeSource.name.toUpperCase()}
              </div>
              <div style={{fontFamily: THEME.mono, fontSize: 14, color: THEME.text, marginTop: 3}}>
                {activeSource.endpoint}
              </div>
            </div>
            <div
              style={{
                padding: '6px 12px',
                borderRadius: 10,
                backgroundColor: 'rgba(134, 237, 202, 0.14)',
                fontFamily: THEME.mono,
                fontSize: 15,
                fontWeight: 800,
                color: THEME.mint,
              }}
            >
              {scannedCount} / 20
            </div>
          </div>
        </div>

        {/* 5x4 Grid of all 20 Sources */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(5, 1fr)',
            gridTemplateRows: 'repeat(4, 1fr)',
            gap: 14,
            height: 822,
          }}
        >
          {SOURCES.map((src, idx) => {
            const cardEnter = spring({
              frame: f - Math.floor(idx * 1.4),
              fps: 30,
              config: {damping: 16},
            });
            const isScanning = f >= 24 && idx === activeIndex;
            const isDone = f >= 24 && idx < activeIndex;
            const allComplete = f >= 645;
            const scanY = (f * 7 + idx * 19) % 100;

            return (
              <div
                key={src.id}
                style={{
                  position: 'relative',
                  borderRadius: 14,
                  backgroundColor: '#111623',
                  border: `1.5px solid ${
                    isScanning
                      ? THEME.mint
                      : isDone || allComplete
                        ? 'rgba(134, 237, 202, 0.35)'
                        : THEME.border
                  }`,
                  boxShadow: isScanning
                    ? '0 0 28px rgba(134, 237, 202, 0.35)'
                    : '0 8px 20px rgba(0, 0, 0, 0.25)',
                  overflow: 'hidden',
                  display: 'flex',
                  flexDirection: 'column',
                  opacity: cardEnter,
                  transform: `scale(${isScanning ? 1.035 : 0.96 + cardEnter * 0.04})`,
                }}
              >
                {/* Mini Browser / Endpoint Top Bar */}
                <div
                  style={{
                    height: 30,
                    padding: '0 10px',
                    backgroundColor: '#192134',
                    borderBottom: `1px solid ${THEME.border}`,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    flexShrink: 0,
                  }}
                >
                  <div style={{display: 'flex', alignItems: 'center', gap: 6}}>
                    <span
                      style={{
                        width: 7,
                        height: 7,
                        borderRadius: '50%',
                        backgroundColor: src.color,
                      }}
                    />
                    <span style={{fontSize: 13, fontWeight: 700, color: THEME.text}}>{src.name}</span>
                  </div>

                  <span
                    style={{
                      fontFamily: THEME.mono,
                      fontSize: 10,
                      padding: '2px 6px',
                      borderRadius: 6,
                      backgroundColor: isScanning
                        ? 'rgba(134, 237, 202, 0.22)'
                        : isDone || allComplete
                          ? 'rgba(132, 223, 181, 0.16)'
                          : 'rgba(255, 255, 255, 0.06)',
                      color: isScanning || isDone || allComplete ? THEME.mint : THEME.muted,
                    }}
                  >
                    {isScanning ? 'SEARCHING' : isDone || allComplete ? 'TRACKED ✓' : src.tag}
                  </span>
                </div>

                {/* Body: Real Page Screenshot OR Live API Feed Terminal */}
                <div style={{position: 'relative', flex: 1, overflow: 'hidden', backgroundColor: '#0c1019'}}>
                  {src.kind === 'screenshot' && src.image ? (
                    <Img
                      src={staticFile(src.image)}
                      style={{
                        width: '100%',
                        height: '100%',
                        objectFit: 'cover',
                        objectPosition: 'top center',
                        filter: isScanning
                          ? 'brightness(1.06) contrast(1.04)'
                          : isDone || allComplete
                            ? 'brightness(0.86)'
                            : 'brightness(0.65)',
                        ...src.imageStyle,
                      }}
                    />
                  ) : (
                    <div
                      style={{
                        padding: '10px 12px',
                        height: '100%',
                        display: 'flex',
                        flexDirection: 'column',
                        justifyContent: 'space-between',
                        fontFamily: THEME.mono,
                      }}
                    >
                      <div style={{fontSize: 11, color: src.color}}>
                        GET https://{src.endpoint}
                      </div>
                      <div
                        style={{
                          fontSize: 11,
                          lineHeight: 1.4,
                          color: THEME.soft,
                          backgroundColor: 'rgba(255,255,255,0.03)',
                          padding: '6px 8px',
                          borderRadius: 8,
                          border: `1px solid ${THEME.border}`,
                        }}
                      >
                        <div>{`{ "role": "QA / SDET",`}</div>
                        <div>{`  "mode": "Remote / EMEA",`}</div>
                        <div>{`  "status": "${isScanning ? '200 SCANNING' : isDone || allComplete ? '200 PARSED' : 'READY'}" }`}</div>
                      </div>
                      <div style={{fontSize: 10.5, color: THEME.muted}}>{src.query}</div>
                    </div>
                  )}

                  {/* Animated Laser Search Beam */}
                  {isScanning && (
                    <div
                      style={{
                        position: 'absolute',
                        left: 0,
                        right: 0,
                        top: `${scanY}%`,
                        height: 3,
                        background: `linear-gradient(90deg, transparent, ${THEME.mint}, transparent)`,
                        boxShadow: `0 0 18px 4px rgba(134, 237, 202, 0.7)`,
                      }}
                    />
                  )}

                  {/* Bottom query overlay pill for screenshots */}
                  {src.kind === 'screenshot' && (
                    <div
                      style={{
                        position: 'absolute',
                        bottom: 6,
                        left: 6,
                        right: 6,
                        padding: '4px 8px',
                        borderRadius: 7,
                        backgroundColor: 'rgba(11, 14, 22, 0.86)',
                        border: `1px solid ${THEME.border}`,
                        fontFamily: THEME.mono,
                        fontSize: 10.5,
                        color: isScanning ? THEME.mint : THEME.soft,
                        whiteSpace: 'nowrap',
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                      }}
                    >
                      🔎 {src.query}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        {/* Footer Cue */}
        <div
          style={{
            marginTop: 14,
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            fontFamily: THEME.mono,
            fontSize: 13,
            color: THEME.soft,
          }}
        >
          <span>
            Ireland agencies &amp; boards first (LinkedIn, Reperio, RealTime, Archer, TechJobs.ie) +
            global ATS &amp; remote feeds
          </span>
          <span style={{color: THEME.mint}}>
            Next → 4-Stage Quality &amp; Geo Filtering Funnel
          </span>
        </div>
      </div>
    </AbsoluteFill>
  );
};
