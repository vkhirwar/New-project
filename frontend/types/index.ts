export type AudioProfile = 'speech' | 'music' | 'ambient' | 'silence';
export type ShotScale = 'extreme_wide' | 'wide' | 'medium' | 'close_up' | 'extreme_close_up';
export type MotionType = 'static' | 'pan' | 'tilt' | 'handheld' | 'tracking' | 'zoom';

export interface ClipFingerprint {
  visualEmbedding: number[];
  audioProfile: AudioProfile;
  shotScale: ShotScale;
  motionType: MotionType;
  dominantColor: [number, number, number];
  speakerId?: string;
  setting: string;
}

export interface EditIntent {
  targetDuration: {
    min: number;
    max: number;
    priority: 'strict' | 'flexible';
  };
  contentFocus: {
    topics: string[];
    speakers: string[];
    sentiment: 'positive' | 'negative' | 'neutral' | 'dramatic' | 'any';
    includeKeywords: string[];
    excludeKeywords: string[];
  };
  style: {
    pacing: 'fast' | 'medium' | 'slow' | 'dynamic';
    energy: number;
    cinematicLevel: number;
    humor: boolean;
    tension: boolean;
  };
  structure: {
    hookType: 'best_moment' | 'question' | 'visual' | 'auto';
    forceChronological: boolean;
    includeTimestamps: [number, number][];
    excludeTimestamps: [number, number][];
  };
  music: {
    requested: boolean;
    genre?: string;
    mood?: string;
    beatSync: boolean;
  };
  refinement: {
    isRefinement: boolean;
    preserveClipIds: string[];
    removeClipIds: string[];
    adjustments: string[];
  };
  rawPrompt: string;
  confidence: number;
  ambiguities: string[];
}

export interface EditClip {
  id: string;
  sourceStart: number;
  sourceEnd: number;
  editStart: number;
  editEnd: number;
  fingerprint: ClipFingerprint;
  transcriptSegmentIds: string[];
  highlightScore: number;
  phase: 'hook' | 'build' | 'payoff';
}

export interface Transition {
  id: string;
  type: 'cut' | 'crossfade' | 'dip_to_black';
  duration: number;
  fromClipId: string;
  toClipId: string;
}

export interface EditState {
  id: string;
  version: number;
  projectId: string;
  createdAt: string;
  updatedAt: string;
  source: {
    videoId: string;
    duration: number;
    resolution: { width: number; height: number };
    fps: number;
    hasAudio: boolean;
  };
  clips: EditClip[];
  transitions: Transition[];
  totalDuration: number;
  audio: {
    sourceVolume: number;
    music?: {
      trackId: string;
      trackName: string;
      url: string;
      volume: number;
      startOffset: number;
      fadeIn: number;
      fadeOut: number;
    };
  };
  editIntent: EditIntent;
  highlightScores: number[];
  structureValidation: {
    hookValid: boolean;
    buildEscalates: boolean;
    payoffStrong: boolean;
    diversityPass: boolean;
    fidelityPass: boolean;
  };
  export?: {
    status: 'pending' | 'processing' | 'completed' | 'failed';
    url?: string;
    format: 'mp4_1080p' | 'mp4_4k' | 'instagram_reels' | 'tiktok' | 'youtube_shorts';
    progress?: number;
  };
}

export interface ValidationResult {
  valid: boolean;
  errors: string[];
  warnings: string[];
}

export type ProcessingState =
  | { status: 'idle' }
  | { status: 'uploading'; progress: number }
  | { status: 'analyzing'; step: 'transcribing' | 'scoring' | 'detecting'; progress: number }
  | { status: 'editing'; progress: number }
  | { status: 'refining'; progress: number }
  | { status: 'exporting'; progress: number; format: string }
  | { status: 'error'; message: string; retryable: boolean }
  | { status: 'complete'; editStateId: string };
