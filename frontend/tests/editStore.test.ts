import { describe, expect, it } from 'vitest';
import { useEditStore } from '@/stores/editStore';
import { EditState } from '@/types';

const validState: EditState = {
  id: 'edit-1',
  version: 1,
  projectId: 'project-1',
  createdAt: new Date().toISOString(),
  updatedAt: new Date().toISOString(),
  source: { videoId: 'v1', duration: 10, resolution: { width: 1920, height: 1080 }, fps: 30, hasAudio: true },
  clips: [
    {
      id: 'c1', sourceStart: 0, sourceEnd: 2, editStart: 0, editEnd: 2, transcriptSegmentIds: [], highlightScore: 0.8, phase: 'hook',
      fingerprint: { visualEmbedding: [0.1], audioProfile: 'speech', shotScale: 'medium', motionType: 'pan', dominantColor: [1, 2, 3], setting: 's1' },
    },
    {
      id: 'c2', sourceStart: 2, sourceEnd: 4, editStart: 2, editEnd: 4, transcriptSegmentIds: [], highlightScore: 0.9, phase: 'payoff',
      fingerprint: { visualEmbedding: [0.2], audioProfile: 'speech', shotScale: 'close_up', motionType: 'tracking', dominantColor: [1, 2, 3], setting: 's2' },
    },
  ],
  transitions: [],
  totalDuration: 4,
  audio: { sourceVolume: 1 },
  editIntent: {
    targetDuration: { min: 3, max: 5, priority: 'flexible' },
    contentFocus: { topics: [], speakers: ['all'], sentiment: 'any', includeKeywords: [], excludeKeywords: [] },
    style: { pacing: 'medium', energy: 0.5, cinematicLevel: 0.5, humor: false, tension: false },
    structure: { hookType: 'auto', forceChronological: false, includeTimestamps: [], excludeTimestamps: [] },
    music: { requested: false, beatSync: false },
    refinement: { isRefinement: false, preserveClipIds: [], removeClipIds: [], adjustments: [] },
    rawPrompt: '', confidence: 1, ambiguities: [],
  },
  highlightScores: [0.8, 0.9],
  structureValidation: { hookValid: true, buildEscalates: true, payoffStrong: true, diversityPass: true, fidelityPass: true },
};

describe('editStore', () => {
  it('pushes and undoes states', () => {
    const first = useEditStore.getState().setEditState(validState);
    expect(first).toBe(true);

    const secondState = { ...validState, version: 2, id: 'edit-2', updatedAt: new Date().toISOString() };
    const second = useEditStore.getState().setEditState(secondState);
    expect(second).toBe(true);

    useEditStore.getState().undo();
    expect(useEditStore.getState().current?.version).toBe(1);

    useEditStore.getState().redo();
    expect(useEditStore.getState().current?.version).toBe(2);
  });
});
