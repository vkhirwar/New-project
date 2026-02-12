import { describe, expect, it } from 'vitest';
import { validateEditState } from '@/lib/validators';
import { EditState } from '@/types';

const baseState: EditState = {
  id: 'edit-1',
  version: 1,
  projectId: 'project-1',
  createdAt: new Date().toISOString(),
  updatedAt: new Date().toISOString(),
  source: {
    videoId: 'video-1',
    duration: 30,
    resolution: { width: 1920, height: 1080 },
    fps: 30,
    hasAudio: true,
  },
  clips: [
    {
      id: 'clip-1',
      sourceStart: 0,
      sourceEnd: 3,
      editStart: 0,
      editEnd: 3,
      transcriptSegmentIds: [],
      highlightScore: 0.8,
      phase: 'hook',
      fingerprint: {
        visualEmbedding: [0.1, 0.2],
        audioProfile: 'speech',
        shotScale: 'medium',
        motionType: 'tracking',
        dominantColor: [10, 20, 30],
        setting: 'indoor_1',
      },
    },
    {
      id: 'clip-2',
      sourceStart: 3,
      sourceEnd: 6,
      editStart: 3,
      editEnd: 6,
      transcriptSegmentIds: [],
      highlightScore: 0.9,
      phase: 'payoff',
      fingerprint: {
        visualEmbedding: [0.3, 0.4],
        audioProfile: 'speech',
        shotScale: 'close_up',
        motionType: 'pan',
        dominantColor: [15, 30, 40],
        setting: 'indoor_2',
      },
    },
  ],
  transitions: [],
  totalDuration: 6,
  audio: { sourceVolume: 1 },
  editIntent: {
    targetDuration: { min: 5, max: 8, priority: 'flexible' },
    contentFocus: { topics: [], speakers: ['all'], sentiment: 'any', includeKeywords: [], excludeKeywords: [] },
    style: { pacing: 'medium', energy: 0.5, cinematicLevel: 0.5, humor: false, tension: false },
    structure: { hookType: 'auto', forceChronological: false, includeTimestamps: [], excludeTimestamps: [] },
    music: { requested: false, beatSync: false },
    refinement: { isRefinement: false, preserveClipIds: [], removeClipIds: [], adjustments: [] },
    rawPrompt: '',
    confidence: 1,
    ambiguities: [],
  },
  highlightScores: [0.8, 0.9],
  structureValidation: {
    hookValid: true,
    buildEscalates: true,
    payoffStrong: true,
    diversityPass: true,
    fidelityPass: true,
  },
};

describe('validateEditState', () => {
  it('accepts a valid state', () => {
    const result = validateEditState(baseState);
    expect(result.valid).toBe(true);
  });

  it('rejects timeline overlap', () => {
    const invalid: EditState = {
      ...baseState,
      clips: [
        baseState.clips[0],
        { ...baseState.clips[1], editStart: 2.5 },
      ],
    };
    const result = validateEditState(invalid);
    expect(result.valid).toBe(false);
    expect(result.errors.some((e) => e.startsWith('TIMELINE_OVERLAP'))).toBe(true);
  });
});
