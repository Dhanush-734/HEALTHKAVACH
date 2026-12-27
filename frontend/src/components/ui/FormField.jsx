import React from 'react';
import { cn } from '../../utils/cn';

export function TextInput({ id, label, helperText, error, className = '', ...props }) {
  return (
    <div className="space-y-1.5">
      {label && (
        <label htmlFor={id} className="block text-xs font-semibold text-[#202020]">
          {label}
        </label>
      )}
      <input
        id={id}
        className={cn(
          'block w-full rounded-2xl border bg-[#FAF7F0] px-4 py-2.5 text-sm text-[#202020] placeholder:text-[#999999] focus:bg-white focus:outline-none focus:ring-2',
          error
            ? 'border-rose-300 focus:ring-rose-200'
            : 'border-[#E5DFD2] focus:border-[#EFB6D8] focus:ring-[#EFB6D8]/40',
          className
        )}
        {...props}
      />
      {error ? (
        <p className="text-xs text-rose-600">{error}</p>
      ) : (
        helperText && <p className="text-xs text-[#777777]">{helperText}</p>
      )}
    </div>
  );
}

export function SelectField({ id, label, options, helperText, className = '', ...props }) {
  return (
    <div className="space-y-1.5">
      {label && (
        <label htmlFor={id} className="block text-xs font-semibold text-[#202020]">
          {label}
        </label>
      )}
      <select
        id={id}
        className={cn(
          'block w-full rounded-2xl border border-[#E5DFD2] bg-[#FAF7F0] px-4 py-2.5 text-sm text-[#202020] focus:border-[#EFB6D8] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#EFB6D8]/40',
          className
        )}
        {...props}
      >
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>
      {helperText && <p className="text-xs text-[#777777]">{helperText}</p>}
    </div>
  );
}
