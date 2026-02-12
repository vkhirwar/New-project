import { create } from 'zustand';
import { ProcessingState } from '@/types';

interface ProcessingStore {
  state: ProcessingState;
  setState: (state: ProcessingState) => void;
  reset: () => void;
}

export const useProcessingStore = create<ProcessingStore>((set) => ({
  state: { status: 'idle' },
  setState: (state) => set({ state }),
  reset: () => set({ state: { status: 'idle' } }),
}));
