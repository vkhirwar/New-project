'use client';

export function ProgressBar({ progress }: { progress: number }) {
  return (
    <div className='h-2 w-full rounded-full bg-white/10'>
      <div className='h-2 rounded-full bg-accentPrimary transition-all' style={{ width: `${Math.max(0, Math.min(100, progress))}%` }} />
    </div>
  );
}
