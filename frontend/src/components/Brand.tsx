import { useId } from 'react'

export const TRIANGLE = 'M120 24 L216 188 L24 188 Z'
export const CREDIT = 'DEVELOPED BY SHASHANK'

/** The NEXUS triangle as a vector. tone="logo" is the cyan to violet mark; tone="ink" is the charcoal version for the lime login panel. */
export function NexusMark({ className = '', tone = 'logo' }: { className?: string; tone?: 'logo' | 'ink' }) {
  const id = 'nm' + useId().replace(/:/g, '')
  return <svg className={`nx-mark ${tone} ${className}`} viewBox="-10 -20 260 250" role="img" aria-label="NEXUS">
    <defs><linearGradient id={id} x1="0.2" y1="0" x2="0.9" y2="1"><stop className="s0" offset="0" /><stop className="s1" offset=".5" /><stop className="s2" offset="1" /></linearGradient></defs>
    <path className="body" d={TRIANGLE} stroke={`url(#${id})`} />
  </svg>
}

/** Logo parts. The wordmark is a transparent PNG: tone="dark" for charcoal backgrounds, tone="light" for light ones. */
export function BrandLogo({ variant = 'mark', tone = 'dark', className = '' }: { variant?: 'mark' | 'wordmark'; tone?: 'dark' | 'light'; className?: string }) {
  if (variant === 'mark') return <span className={`nx-logo nx-logo-mark ${className}`}><NexusMark tone={tone === 'light' ? 'ink' : 'logo'} /></span>
  return <span className={`nx-logo nx-logo-wordmark ${className}`}><img src={`/brand/wordmark-${tone}.png`} alt="NEXUS" draggable={false} /></span>
}

/** Mark and wordmark side by side, used in the sidebar. */
export function BrandLockup({ collapsed = false, tone = 'dark', className = '' }: { collapsed?: boolean; tone?: 'dark' | 'light'; className?: string }) {
  return <span className={`nx-lockup ${className}`}>
    <BrandLogo variant="mark" tone={tone} className="nx-lockup-mark" />
    {!collapsed && <BrandLogo variant="wordmark" tone={tone} className="nx-lockup-word" />}
  </span>
}
