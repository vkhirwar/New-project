'use client';

export function Toast({ message }: { message: string }) {
  return <div className='rounded-md border border-white/10 bg-bgTertiary px-3 py-2 text-sm'>{message}</div>;
}
