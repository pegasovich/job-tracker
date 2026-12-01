import React from 'react';
import {AbsoluteFill, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {Backdrop} from '../components/Backdrop';
import {THEME} from '../theme';

const CARDS = [
  {
    badge: '🌱 Source: Greenhouse (Direct ATS)',
    title: 'Senior QA Automation Engineer (Playwright / Python)',
    company: 'Cloudflare',
    location: 'Remote (EMEA / Ireland)',
    salary: '€85,000 - €105,000 / year',
    format: '🏡 Remote',
    tags: ['#Playwright', '#Python', '#CI_CD'],
    button: 'Open Vacancy on Greenhouse',
    delay: 14,
  },
  {
    badge: '🇮🇪 Source: Reperio Human Capital',
    title: 'SDET / Test Automation Contract',
    company: 'Dublin FinTech (Remote IE)',
    location: 'Ireland (Remote)',
    salary: '€450 - €525 / day (B2B)',
    format: '🏡 Remote',
    tags: ['#Selenium', '#API_Testing', '#Contract'],
    button: 'Open Vacancy on Reperio',
    delay: 46,
  },
  {
    badge: '🔵 Source: LinkedIn',
    title: 'QA Engineer — Distributed Systems',
    company: 'GitLab',
    location: 'Europe / Worldwide Remote',
    salary: '$95,000 - $120,000',
    format: '🏡 Remote · ⚡ Easy Apply check',
    tags: ['#SDET', '#Ruby', '#Docker'],
    button: 'Open Vacancy on LinkedIn',
    delay: 78,
  },
];

export const Scene4Telegram: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const leftSpring = spring({frame: frame - 4, fps, config: {damping: 16}});
  const phoneSpring = spring({frame: frame - 10, fps, config: {damping: 15}});

  return (
    <AbsoluteFill style={{color: THEME.text, fontFamily: THEME.sans}}>
      <Backdrop chapter="Telegram Alerts" chapterIndex={4} totalChapters={7} />

      <div
        style={{
          position: 'absolute',
          inset: 0,
          padding: '118px 72px 54px',
          display: 'grid',
          gridTemplateColumns: '0.95fr 1.25fr',
          gap: 56,
          alignItems: 'center',
        }}
      >
        {/* Left Explanatory Column */}
        <div
          style={{
            opacity: leftSpring,
            transform: `translateY(${(1 - leftSpring) * 24}px)`,
          }}
        >
          <div style={{fontFamily: THEME.mono, fontSize: 14, color: THEME.mint, letterSpacing: '0.12em'}}>
            03 // INSTANT TELEGRAM DISPATCH
          </div>
          <h2 style={{margin: '10px 0 0', fontSize: 52, fontWeight: 800, lineHeight: 1.08, letterSpacing: '-0.03em'}}>
            Clean HTML Cards, Zero Spam
          </h2>
          <p style={{fontSize: 22, lineHeight: 1.5, color: THEME.soft, marginTop: 22}}>
            Every verified match arrives formatted with provider badges, extracted salary / B2B day
            rates, strict remote confirmation, and escaped safe URLs.
          </p>

          <div style={{display: 'flex', flexDirection: 'column', gap: 14, marginTop: 32}}>
            {[
              'Source-specific badges for all 20 providers',
              'Salary & EUR/USD B2B day-rate extraction',
              'LinkedIn Easy Apply screening-question reminder',
              'Atomic persistence: never marks failed alerts as seen',
            ].map((point, idx) => {
              const pSpring = spring({frame: frame - (24 + idx * 8), fps, config: {damping: 16}});
              return (
                <div
                  key={point}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 14,
                    padding: '14px 18px',
                    borderRadius: 14,
                    backgroundColor: THEME.panel,
                    border: `1px solid ${THEME.border}`,
                    opacity: pSpring,
                    transform: `translateX(${(1 - pSpring) * -20}px)`,
                  }}
                >
                  <span style={{color: THEME.mint, fontFamily: THEME.mono, fontWeight: 800}}>✓</span>
                  <span style={{fontSize: 18, color: THEME.text}}>{point}</span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Right Telegram Mockup Window */}
        <div
          style={{
            borderRadius: 24,
            backgroundColor: '#131a29',
            border: `1px solid ${THEME.borderBright}`,
            boxShadow: '0 30px 80px rgba(0, 0, 0, 0.55)',
            overflow: 'hidden',
            transform: `translateY(${(1 - phoneSpring) * 36}px)`,
            opacity: phoneSpring,
          }}
        >
          {/* Telegram Header */}
          <div
            style={{
              padding: '18px 24px',
              backgroundColor: '#1b2438',
              borderBottom: `1px solid ${THEME.border}`,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
            }}
          >
            <div style={{display: 'flex', alignItems: 'center', gap: 14}}>
              <div
                style={{
                  width: 42,
                  height: 42,
                  borderRadius: '50%',
                  background: `linear-gradient(135deg, ${THEME.blue}, ${THEME.violet})`,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontWeight: 800,
                  fontSize: 16,
                }}
              >
                QA
              </div>
              <div>
                <div style={{fontSize: 18, fontWeight: 700}}>QA Remote Job Tracker Bot</div>
                <div style={{fontSize: 13, color: THEME.mint}}>bot · automated alerts active</div>
              </div>
            </div>
            <div style={{fontFamily: THEME.mono, fontSize: 12, color: THEME.muted}}>
              telegram_notifier.py
            </div>
          </div>

          {/* Chat Bubbles */}
          <div style={{padding: 24, display: 'flex', flexDirection: 'column', gap: 16}}>
            {CARDS.map((card) => {
              const cardSpring = spring({
                frame: frame - card.delay,
                fps,
                config: {damping: 14, stiffness: 120},
              });
              return (
                <div
                  key={card.title}
                  style={{
                    padding: '16px 20px',
                    borderRadius: 16,
                    backgroundColor: '#1a2336',
                    border: `1px solid ${THEME.border}`,
                    transform: `translateY(${(1 - cardSpring) * 28}px) scale(${0.96 + cardSpring * 0.04})`,
                    opacity: cardSpring,
                  }}
                >
                  <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
                    <span style={{fontSize: 14, fontWeight: 700, color: THEME.mint}}>{card.badge}</span>
                    <span style={{fontFamily: THEME.mono, fontSize: 12, color: THEME.muted}}>
                      {card.format}
                    </span>
                  </div>
                  <div style={{fontSize: 20, fontWeight: 700, marginTop: 6}}>{card.title}</div>
                  <div style={{fontSize: 15, color: THEME.soft, marginTop: 4}}>
                    <b>{card.company}</b> · {card.location} ·{' '}
                    <span style={{color: THEME.green, fontWeight: 600}}>{card.salary}</span>
                  </div>
                  <div
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      marginTop: 10,
                    }}
                  >
                    <div style={{display: 'flex', gap: 8}}>
                      {card.tags.map((t) => (
                        <span
                          key={t}
                          style={{
                            fontFamily: THEME.mono,
                            fontSize: 12,
                            color: THEME.blue,
                            backgroundColor: 'rgba(115, 185, 255, 0.1)',
                            padding: '3px 8px',
                            borderRadius: 6,
                          }}
                        >
                          {t}
                        </span>
                      ))}
                    </div>
                    <span
                      style={{
                        fontSize: 13,
                        fontWeight: 600,
                        color: THEME.blue,
                        textDecoration: 'underline',
                      }}
                    >
                      {card.button} →
                    </span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
