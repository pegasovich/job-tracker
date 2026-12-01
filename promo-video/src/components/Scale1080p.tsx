import React from 'react';
import {AbsoluteFill} from 'remotion';

export const Scale1080p: React.FC<{children: React.ReactNode}> = ({children}) => {
  return (
    <AbsoluteFill style={{overflow: 'hidden'}}>
      <div
        style={{
          width: 1920,
          height: 1080,
          transform: 'scale(1.3333333)',
          transformOrigin: 'top left',
          position: 'relative',
        }}
      >
        {children}
      </div>
    </AbsoluteFill>
  );
};
