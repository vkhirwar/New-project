'use client';

import { InputHTMLAttributes } from 'react';

export function Slider(props: InputHTMLAttributes<HTMLInputElement>) {
  return <input type='range' {...props} />;
}
