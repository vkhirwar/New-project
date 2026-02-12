'use client';

import { ReactNode } from 'react';

export function Modal({ children }: { children: ReactNode }) {
  return <div className='rounded-xl border border-white/10 bg-bgSecondary p-4'>{children}</div>;
}
