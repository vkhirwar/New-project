'use client';

import { useState } from 'react';

interface PromptInputProps {
  disabled: boolean;
  onGenerate: (prompt: string) => Promise<void>;
}

export function PromptInput({ disabled, onGenerate }: PromptInputProps) {
  const [prompt, setPrompt] = useState('');
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit() {
    if (!prompt.trim() || disabled || submitting) return;
    setSubmitting(true);
    try {
      await onGenerate(prompt.trim());
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <textarea
        className='h-24 w-full rounded-md border border-white/10 bg-bgSecondary p-3 text-sm disabled:opacity-50'
        placeholder='Describe your edit intent'
        value={prompt}
        onChange={(e) => setPrompt(e.target.value)}
        disabled={disabled || submitting}
      />
      <button
        className='mt-2 rounded-md bg-accentPrimary px-3 py-2 text-sm font-semibold text-black disabled:opacity-50'
        onClick={handleSubmit}
        disabled={disabled || submitting || !prompt.trim()}
      >
        {submitting ? 'Generating...' : 'Generate Edit'}
      </button>
    </div>
  );
}
