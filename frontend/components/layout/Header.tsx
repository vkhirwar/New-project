'use client';

export function Header({ exportDisabled = false }: { exportDisabled?: boolean }) {
  return (
    <header className='flex items-center justify-between border-b border-white/10 py-4'>
      <span className='font-semibold'>AI Cinematic Editor</span>
      <button className='rounded-md bg-accentPrimary px-3 py-2 text-sm font-semibold text-black disabled:opacity-50' disabled={exportDisabled}>
        Export
      </button>
    </header>
  );
}
