'use client';

import { useEditStore } from '@/stores/editStore';

export function useEditHistory() {
  const undo = useEditStore((s) => s.undo);
  const redo = useEditStore((s) => s.redo);
  const historyIndex = useEditStore((s) => s.historyIndex);
  const historyLength = useEditStore((s) => s.history.length);

  return {
    undo,
    redo,
    canUndo: historyIndex > 0,
    canRedo: historyIndex >= 0 && historyIndex < historyLength - 1,
  };
}
