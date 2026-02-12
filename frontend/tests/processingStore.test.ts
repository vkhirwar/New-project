import { describe, expect, it } from 'vitest';
import { useProcessingStore } from '@/stores/processingStore';


describe('processing store', () => {
  it('sets and resets processing status', () => {
    useProcessingStore.getState().setState({ status: 'editing', progress: 20 });
    expect(useProcessingStore.getState().state.status).toBe('editing');

    useProcessingStore.getState().reset();
    expect(useProcessingStore.getState().state.status).toBe('idle');
  });
});
