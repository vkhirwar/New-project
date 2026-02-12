import { create } from 'zustand';

export type RefinementUiState = 'IDLE' | 'REFINING' | 'PROCESSING' | 'PREVIEW_READY';

interface UiStore {
  refinementOpen: boolean;
  refinementState: RefinementUiState;
  pendingChanges: boolean;
  errorMessage: string | null;
  setRefinementOpen: (open: boolean) => void;
  setRefinementState: (state: RefinementUiState) => void;
  setPendingChanges: (pending: boolean) => void;
  setErrorMessage: (message: string | null) => void;
}

export const useUiStore = create<UiStore>((set) => ({
  refinementOpen: true,
  refinementState: 'IDLE',
  pendingChanges: false,
  errorMessage: null,
  setRefinementOpen: (refinementOpen) => set({ refinementOpen }),
  setRefinementState: (refinementState) => set({ refinementState }),
  setPendingChanges: (pendingChanges) => set({ pendingChanges }),
  setErrorMessage: (errorMessage) => set({ errorMessage }),
}));
