'use client';

export function ProcessingOverlay({ message }: { message: string }) {
  return (
    <div className='fixed inset-0 z-50 flex items-center justify-center bg-black/60'>
      <div className='rounded-xl border border-white/10 bg-bgSecondary px-6 py-4 text-sm'>{message}</div>
    </div>
  );
}
