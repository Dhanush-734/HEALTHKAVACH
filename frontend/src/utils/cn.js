/**
 * Join conditional class names cleanly without external dependencies.
 * @param  {...(string|false|null|undefined)} classes
 * @returns {string}
 */
export function cn(...classes) {
  return classes.filter(Boolean).join(' ');
}

/**
 * Format an ISO timestamp for enterprise dashboard display.
 * @param {string|null|undefined} isoString
 * @returns {string}
 */
export function formatUtcTimestamp(isoString) {
  if (!isoString) return 'Not available';
  const parsed = new Date(isoString);
  if (Number.isNaN(parsed.getTime())) return 'Invalid timestamp';
  return parsed.toISOString().replace('T', ' ').slice(0, 19) + ' UTC';
}
