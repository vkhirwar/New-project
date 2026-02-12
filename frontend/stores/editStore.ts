import { create } from 'zustand';
import { produce } from 'immer';
import { EditState } from '@/types';
import { validateEditState } from '@/lib/validators';

interface EditStore {
  current: EditState | null;
  history: EditState[];
  historyIndex: number;
  lastError: string | null;
  setEditState: (state: EditState) => boolean;
  undo: () => void;
  redo: () => void;
}

const MAX_HISTORY = 20;

export const useEditStore = create<EditStore>((set, get) => ({
  current: null,
  history: [],
  historyIndex: -1,
  lastError: null,
  setEditState: (state) => {
    const validation = validateEditState(state);
    if (!validation.valid) {
      console.error('Invalid EditState received', { validation, state });
      set({ lastError: validation.errors.join(', ') });
      return false;
    }

    set(
      produce((draft: EditStore) => {
        const nextHistory = draft.history.slice(0, draft.historyIndex + 1);
        nextHistory.push(state);
        draft.history = nextHistory.slice(-MAX_HISTORY);
        draft.historyIndex = draft.history.length - 1;
        draft.current = state;
        draft.lastError = null;
      })
    );
    return true;
  },
  undo: () => {
    const { historyIndex, history } = get();
    if (historyIndex <= 0) return;
    const nextIndex = historyIndex - 1;
    set({ historyIndex: nextIndex, current: history[nextIndex] });
  },
  redo: () => {
    const { historyIndex, history } = get();
    if (historyIndex >= history.length - 1) return;
    const nextIndex = historyIndex + 1;
    set({ historyIndex: nextIndex, current: history[nextIndex] });
  },
}));
