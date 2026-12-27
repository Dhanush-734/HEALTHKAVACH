import React from 'react';
import { cn } from '../../utils/cn';

export function Card({ children, className = '' }) {
  return (
    <div
      className={cn(
        'rounded-[22px] bg-white border border-[#E7E1D4] shadow-soft',
        className
      )}
    >
      {children}
    </div>
  );
}

export function CardHeader({ children, className = '' }) {
  return <div className={cn('px-6 pt-5 pb-3', className)}>{children}</div>;
}

export function CardTitle({ children, className = '' }) {
  return (
    <h3 className={cn('text-[16px] font-semibold tracking-tight text-[#202124]', className)}>
      {children}
    </h3>
  );
}

export function CardDescription({ children, className = '' }) {
  return <p className={cn('mt-0.5 text-xs text-[#737373]', className)}>{children}</p>;
}

export function CardContent({ children, className = '' }) {
  return <div className={cn('px-6 pb-5 pt-2', className)}>{children}</div>;
}
