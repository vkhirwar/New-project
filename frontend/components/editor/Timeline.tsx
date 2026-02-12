'use client';

import { useEditStore } from '@/stores/editStore';

export function Timeline() {
  const editState = useEditStore((s) => s.current);

  if (!editState) {
    return <div className='h-40 rounded-xl border border-white/10 bg-bgSecondary p-4 text-sm text-textSecondary'>No timeline yet.</div>;
  }

  return (
    <div className='h-40 overflow-x-auto rounded-xl border border-white/10 bg-bgSecondary p-4'>
      <div className='flex min-w-max gap-3'>
        {editState.clips.map((clip) => (
          <div key={clip.id} className='w-40 rounded-md border border-white/10 bg-bgTertiary p-2'>
            <p className='truncate text-xs text-textSecondary'>{clip.phase.toUpperCase()}</p>
            <p className='mt-1 text-sm'>{clip.highlightScore.toFixed(2)}</p>
            <p className='text-xs text-textSecondary'>
              {clip.sourceStart.toFixed(1)}s - {clip.sourceEnd.toFixed(1)}s
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
