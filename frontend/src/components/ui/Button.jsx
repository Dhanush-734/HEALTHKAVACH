import React from 'react';
import { cn } from '../../utils/cn';

const VARIANT_CLASSES = {
  primary: 'bg-[#6245D9] text-white hover:bg-[#5237C4] shadow-soft',
  secondary: 'bg-[#EDB6D9] text-[#202124] hover:bg-[#e5a4ce]',
  outline:
    'border border-[#E4DFD3] bg-white text-[#202124] hover:bg-[#F8F6EF]',
  ghost: 'bg-transparent text-[#737373] hover:bg-black/5 hover:text-[#202124]',
};

const SIZE_CLASSES = {
  sm: 'h-8 px-3.5 text-xs rounded-full gap-1.5',
  md: 'h-9 px-4 text-xs rounded-full gap-2',
  lg: 'h-10 px-5 text-sm rounded-full gap-2',
};

export function Button({
  children,
  variant = 'primary',
  size = 'md',
  type = 'button',
  className = '',
  disabled = false,
  ...props
}) {
  return (
    <button
      type={type}
      disabled={disabled}
      className={cn(
        'inline-flex items-center justify-center font-medium transition-all duration-150 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#6245D9] disabled:cursor-not-allowed disabled:opacity-50',
        VARIANT_CLASSES[variant] || VARIANT_CLASSES.primary,
        SIZE_CLASSES[size] || SIZE_CLASSES.md,
        className
      )}
      {...props}
    >
      {children}
    </button>
  );
}
