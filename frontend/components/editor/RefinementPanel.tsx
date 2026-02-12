'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { useUiStore } from '@/stores/uiStore';

type RefinementOperation =
  | 'free_text'
  | 'more_energy'
  | 'slower_cinematic'
  | 'tighter_punchier'
  | 'different_opening'
  | 'better_ending'
  | 'start_over';

interface RefinementPanelProps {
  disabled: boolean;
  onApply: (operation: RefinementOperation, prompt: string) => Promise<void>;
}

const refinementPanelVariants = {
  hidden: { y: '100%', opacity: 0 },
  visible: { y: 0, opacity: 1, transition: { type: 'spring', damping: 25, stiffness: 200 } },
};

export function RefinementPanel({ disabled, onApply }: RefinementPanelProps) {
  const uiState = useUiStore((s) => s.refinementState);
  const setUiState = useUiStore((s) => s.setRefinementState);
  const setPendingChanges = useUiStore((s) => s.setPendingChanges);
  const pendingChanges = useUiStore((s) => s.pendingChanges);

  const [operation, setOperation] = useState<RefinementOperation>('free_text');
  const [prompt, setPrompt] = useState('');

  const processing = uiState === 'PROCESSING';

  async function apply() {
    if (disabled || processing) return;
    setUiState('PROCESSING');
    try {
      await onApply(operation, prompt.trim() || operation.replaceAll('_', ' '));
      setUiState('PREVIEW_READY');
      setPendingChanges(false);
    } catch {
      setUiState('IDLE');
    }
  }

  function markDirty() {
    if (uiState === 'IDLE' || uiState === 'PREVIEW_READY') {
      setUiState('REFINING');
    }
    setPendingChanges(true);
  }

  return (
    <motion.section className='rounded-xl border border-white/10 bg-bgSecondary p-4' variants={refinementPanelVariants} initial='hidden' animate='visible'>
      <p className='text-sm text-textSecondary'>Refinement</p>
      <select
        className='mt-2 w-full rounded-md border border-white/10 bg-bgTertiary px-3 py-2 text-sm'
        value={operation}
        disabled={disabled || processing}
        onChange={(e) => {
          setOperation(e.target.value as RefinementOperation);
          markDirty();
        }}
      >
        <option value='free_text'>Free-text refinement</option>
        <option value='more_energy'>More energy</option>
        <option value='slower_cinematic'>Slower, more cinematic</option>
        <option value='tighter_punchier'>Tighter / punchier</option>
        <option value='different_opening'>Different opening</option>
        <option value='better_ending'>Better ending</option>
        <option value='start_over'>Start over</option>
      </select>

      <textarea
        className='mt-2 h-20 w-full rounded-md border border-white/10 bg-bgTertiary p-3 text-sm'
        placeholder='Describe the change you want'
        value={prompt}
        disabled={disabled || processing}
        onChange={(e) => {
          setPrompt(e.target.value);
          markDirty();
        }}
      />

      <button
        className='mt-3 rounded-md bg-accentPrimary px-3 py-2 text-sm font-semibold text-black disabled:opacity-50'
        onClick={apply}
        disabled={disabled || processing || !pendingChanges}
      >
        {processing ? 'Applying...' : 'Apply Changes'}
      </button>
    </motion.section>
  );
}
