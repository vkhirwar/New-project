'use client';

import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { startExport } from '@/lib/api';

interface ExportPageProps {
  params: { id: string };
}

export default function ExportPage({ params }: ExportPageProps) {
  const [editId, setEditId] = useState('');
  const [format, setFormat] = useState('instagram_reels');
  const [burnMusic, setBurnMusic] = useState(false);

  const mutation = useMutation({
    mutationFn: () => startExport(editId, format, burnMusic),
  });

  return (
    <main className='mx-auto min-h-screen max-w-4xl px-6 py-8'>
      <h1 className='text-3xl font-bold'>Export</h1>
      <p className='mt-2 text-sm text-textSecondary'>Start export using one of the supported presets.</p>

      <div className='mt-4 space-y-3 rounded-xl border border-white/10 bg-bgSecondary p-4'>
        <input
          className='w-full rounded-md border border-white/10 bg-bgTertiary px-3 py-2 text-sm'
          value={editId}
          onChange={(e) => setEditId(e.target.value)}
          placeholder='Edit ID'
        />

        <select className='w-full rounded-md border border-white/10 bg-bgTertiary px-3 py-2 text-sm' value={format} onChange={(e) => setFormat(e.target.value)}>
          <option value='instagram_reels'>Instagram Reels</option>
          <option value='tiktok'>TikTok</option>
          <option value='youtube_shorts'>YouTube Shorts</option>
          <option value='mp4_1080p'>General 1080p</option>
          <option value='mp4_4k'>General 4K</option>
        </select>

        <label className='flex items-center gap-2 text-sm'>
          <input type='checkbox' checked={burnMusic} onChange={(e) => setBurnMusic(e.target.checked)} />
          Burn music into export
        </label>

        <button
          className='rounded-md bg-accentPrimary px-3 py-2 text-sm font-semibold text-black disabled:opacity-50'
          disabled={!editId || mutation.isPending}
          onClick={() => mutation.mutate()}
        >
          {mutation.isPending ? 'Starting export...' : 'Start Export'}
        </button>

        {mutation.data && <p className='text-xs text-accentSuccess'>Export started: {mutation.data.exportId}</p>}
        {mutation.error && <p className='text-xs text-accentDanger'>{(mutation.error as Error).message}</p>}
      </div>

      <p className='mt-3 text-xs text-textSecondary'>Project: {params.id}</p>
    </main>
  );
}
