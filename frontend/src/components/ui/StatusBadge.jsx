import React from 'react';
import { cn } from '../../utils/cn';

const TONE_MAP = {
  success: {
    badge: 'bg-[#299B68]/15 text-[#299B68]',
    dot: 'bg-[#299B68]',
  },
  info: {
    badge: 'bg-[#6245D9]/12 text-[#6245D9]',
    dot: 'bg-[#6245D9]',
  },
  cyan: {
    badge: 'bg-[#EDB6D9]/65 text-[#202124]',
    dot: 'bg-[#202124]',
  },
  warning: {
    badge: 'bg-[#D69B35]/18 text-[#9E6B15]',
    dot: 'bg-[#D69B35]',
  },
  error: {
    badge: 'bg-[#D75C5C]/15 text-[#D75C5C]',
    dot: 'bg-[#D75C5C]',
  },
  neutral: {
    badge: 'bg-[#EFECE4] text-[#737373]',
    dot: 'bg-[#737373]',
  },
};

export function StatusBadge({ label, tone = 'neutral', showDot = true, className = '' }) {
  const palette = TONE_MAP[tone] || TONE_MAP.neutral;
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-medium whitespace-nowrap',
        palette.badge,
        className
      )}
    >
      {showDot && <span className={cn('h-1.5 w-1.5 rounded-full', palette.dot)} />}
      {label}
    </span>
  );
}
