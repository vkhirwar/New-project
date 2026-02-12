'use client';

import { PromptInput } from '@/components/editor/PromptInput';

interface EditControlsProps {
  disabled: boolean;
  onGenerate: (prompt: string) => Promise<void>;
}

export function EditControls({ disabled, onGenerate }: EditControlsProps) {
  return (
    <aside className='rounded-xl border border-white/10 bg-bgSecondary p-4'>
      <PromptInput disabled={disabled} onGenerate={onGenerate} />
    </aside>
  );
}
