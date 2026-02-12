'use client';

import { useEffect, useState } from 'react';
import { API_BASE } from '@/lib/api';

interface DebugInfoPanelProps {
  editId: string | null;
}

export function DebugInfoPanel({ editId }: DebugInfoPanelProps) {
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState<Array<any>>([]);

  useEffect(() => {
    const listener = (event: KeyboardEvent) => {
      if (event.ctrlKey && event.shiftKey && event.key.toLowerCase() === 'd') {
        event.preventDefault();
        setOpen((v) => !v);
      }
    };
    window.addEventListener('keydown', listener);
    return () => window.removeEventListener('keydown', listener);
  }, []);

  useEffect(() => {
    if (!open || !editId) return;
    fetch(`${API_BASE}/api/edits/${editId}/transitions`)
      .then((res) => res.json())
      .then((data) => setItems(data.items ?? []))
      .catch(() => setItems([]));
  }, [editId, open]);

  if (!open) return null;

  return (
    <section className='mt-4 rounded-xl border border-white/10 bg-bgSecondary p-4'>
      <p className='text-sm text-textSecondary'>Debug Info (last 10 transitions)</p>
      <div className='mt-2 space-y-2 text-xs text-textSecondary'>
        {items.map((item, index) => (
          <div key={index} className='rounded-md border border-white/10 p-2'>
            <p>{item.timestamp}</p>
            <p>
              v{item.beforeVersion ?? '-'} {'->'} v{item.afterVersion} | {item.durationMs}ms
            </p>
          </div>
        ))}
      </div>
    </section>
  );
}
