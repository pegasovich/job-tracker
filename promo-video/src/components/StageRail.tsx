import React from 'react';
import {interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {THEME} from '../theme';

const STAGES = [
  'SOURCES',
  'FILTER',
  'ALERT',
  'APPLY',
  'JIRA',
  'ATLAS',
  'CLOUD',
] as const;

type StageRailProps = {
  activeStage: number;
  accentColor?: string;
  floating?: boolean;
};

export const StageRail: React.FC<StageRailProps> = ({
  activeStage,
  accentColor = THEME.mint,
  floating = false,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: 8,
        padding: floating ? '9px 16px' : 0,
        borderRadius: floating ? 999 : 0,
        backgroundColor: floating ? 'rgba(11, 14, 22, 0.82)' : 'transparent',
        border: floating ? `1px solid ${THEME.border}` : 'none',
        boxShadow: floating ? '0 10px 28px rgba(0, 0, 0, 0.32)' : 'none',
      }}
    >
      {STAGES.map((label, index) => {
        const stageNumber = index + 1;
        const isCurrent = stageNumber === activeStage;
        const isComplete = stageNumber < activeStage;
        const reveal = spring({
          frame: frame - index * 3,
          fps,
          config: {damping: 18, stiffness: 180},
        });
        const pulse = isCurrent
          ? 1 + Math.sin(frame / 7) * 0.06
          : 1;

        return (
          <React.Fragment key={label}>
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 6,
                opacity: 0.42 + reveal * 0.58,
                transform: `translateY(${(1 - reveal) * 5}px)`,
              }}
            >
              <span
                style={{
                  width: isCurrent ? 17 : 10,
                  height: 10,
                  borderRadius: 999,
                  display: 'inline-block',
                  transform: `scale(${pulse})`,
                  backgroundColor: isCurrent || isComplete ? accentColor : 'rgba(195, 201, 218, 0.28)',
                  boxShadow: isCurrent ? `0 0 15px ${accentColor}` : 'none',
                  transition: 'width 120ms linear',
                }}
              />
              <span
                style={{
                  fontFamily: THEME.mono,
                  fontSize: 10,
                  fontWeight: 700,
                  letterSpacing: '0.07em',
                  color: isCurrent ? accentColor : isComplete ? THEME.soft : THEME.muted,
                }}
              >
                {label}
              </span>
            </div>
            {index < STAGES.length - 1 && (
              <span
                style={{
                  width: 15,
                  height: 1,
                  display: 'inline-block',
                  background: `linear-gradient(90deg, ${
                    stageNumber < activeStage ? accentColor : 'rgba(195, 201, 218, 0.2)'
                  }, rgba(195, 201, 218, 0.16))`,
                  opacity: interpolate(frame, [0, 18], [0.2, 1], {extrapolateRight: 'clamp'}),
                }}
              />
            )}
          </React.Fragment>
        );
      })}
    </div>
  );
};
