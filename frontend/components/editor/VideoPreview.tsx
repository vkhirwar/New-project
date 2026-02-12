'use client';

import { useEditStore } from '@/stores/editStore';

interface VideoPreviewProps {
  onRetryInvalid: () => void;
}

export function VideoPreview({ onRetryInvalid }: VideoPreviewProps) {
  const editState = useEditStore((s) => s.current);
  const lastError = useEditStore((s) => s.lastError);

  if (lastError) {
    return (
      <div className='aspect-video w-full rounded-xl border border-accentDanger/40 bg-bgTertiary p-4'>
        <p className='text-sm text-accentDanger'>Preview unavailable: invalid EditState ({lastError})</p>
        <button className='mt-3 rounded-md bg-accentPrimary px-3 py-2 text-sm font-semibold text-black' onClick={onRetryInvalid}>
          Retry
        </button>
      </div>
    );
  }

  if (!editState) {
    return (
      <div className='aspect-video w-full rounded-xl border border-white/10 bg-bgTertiary p-4'>
        <div className='flex h-full items-center justify-center text-sm text-textSecondary'>Generate an edit to preview.</div>
      </div>
    );
  }

  return (
    <div className='aspect-video w-full rounded-xl border border-white/10 bg-bgTertiary p-4'>
      <div className='flex h-full flex-col justify-between'>
        <p className='text-sm text-textSecondary'>Edit v{editState.version} | Duration {editState.totalDuration.toFixed(1)}s</p>
        <p className='text-xs text-textSecondary'>Source: {editState.source.videoId}</p>
      </div>
    </div>
  );
}
