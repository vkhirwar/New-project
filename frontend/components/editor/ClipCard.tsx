'use client';

export function ClipCard({ label }: { label: string }) {
  return <div className='rounded-md border border-white/10 bg-bgTertiary p-2 text-xs'>{label}</div>;
}
