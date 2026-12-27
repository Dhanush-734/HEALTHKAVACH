import React from 'react';

/**
 * Clean minimal HEALTH KAVACH AI brand mark for the #171717 sidebar.
 */
export function BrandLogo({ compact = false }) {
  return (
    <div className="flex items-center gap-3 select-none">
      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#EDB6D9] text-[#171717]">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <path
            d="M3 12H7.5L10 5L14 19L16.5 12H21"
            stroke="#171717"
            strokeWidth="2.2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </div>
      {!compact && (
        <div className="min-w-0">
          <div className="flex items-center gap-1.5">
            <span className="whitespace-nowrap text-[14.5px] font-semibold tracking-tight text-white">
              HEALTH KAVACH AI
            </span>
          </div>
          <p className="mt-0.5 text-[10px] leading-tight font-normal text-neutral-400">
            Protecting Data. Empowering Research.
          </p>
        </div>
      )}
    </div>
  );
}
