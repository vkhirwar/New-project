import { EditState, ValidationResult } from '@/types';

export function validateEditState(state: EditState): ValidationResult {
  const errors: string[] = [];

  if (!state.id) errors.push('MISSING_EDIT_ID');
  if (!state.clips || state.clips.length === 0) errors.push('NO_CLIPS');
  if (!state.source) errors.push('MISSING_SOURCE');

  for (const clip of state.clips) {
    if (clip.sourceStart >= clip.sourceEnd) errors.push(`INVALID_CLIP_RANGE:${clip.id}`);
    if (clip.sourceEnd > state.source.duration) errors.push(`CLIP_EXCEEDS_SOURCE:${clip.id}`);
    if (clip.editStart === undefined || clip.editEnd === undefined) errors.push(`MISSING_TIMELINE_POS:${clip.id}`);
  }

  const sorted = [...state.clips].sort((a, b) => a.editStart - b.editStart);
  for (let i = 1; i < sorted.length; i++) {
    const gap = sorted[i].editStart - sorted[i - 1].editEnd;
    if (gap > 0.1) errors.push(`TIMELINE_GAP:${sorted[i - 1].id}->${sorted[i].id}`);
    if (gap < -0.1) errors.push(`TIMELINE_OVERLAP:${sorted[i - 1].id}->${sorted[i].id}`);
  }

  const computedDuration = sorted[sorted.length - 1]?.editEnd ?? 0;
  if (Math.abs(computedDuration - state.totalDuration) > 0.5) errors.push('DURATION_MISMATCH');

  const phases = state.clips.map((c) => c.phase);
  if (phases[0] !== 'hook') errors.push('MISSING_HOOK');
  if (phases[phases.length - 1] !== 'payoff') errors.push('MISSING_PAYOFF');

  return { valid: errors.length === 0, errors, warnings: [] };
}
