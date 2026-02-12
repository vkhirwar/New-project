'use client';

import { ButtonHTMLAttributes } from 'react';

export function Button(props: ButtonHTMLAttributes<HTMLButtonElement>) {
  return <button {...props} className={`rounded-md px-4 py-2 ${props.className ?? ''}`.trim()} />;
}
