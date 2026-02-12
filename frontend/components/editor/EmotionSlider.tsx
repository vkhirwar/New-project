'use client';

export function EmotionSlider({ label }: { label: string }) {
  return (
    <label className='block text-sm'>
      <span className='mb-2 block text-textSecondary'>{label}</span>
      <input type='range' min={0} max={100} defaultValue={50} className='w-full' />
    </label>
  );
}
