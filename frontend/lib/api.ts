import { EditState } from '@/types';

// Permanent networking model: browser always calls same-origin /api proxy.
const API_BASE = '';

interface ApiErrorBody {
  error: string;
  code: string;
  details?: string;
  retryable: boolean;
}

export class ApiError extends Error {
  code: string;
  retryable: boolean;

  constructor(body: ApiErrorBody) {
    super(body.error);
    this.code = body.code;
    this.retryable = body.retryable;
  }
}

async function request<T>(path: string, init: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: {
        'Content-Type': 'application/json',
        ...(init.headers ?? {}),
      },
    });
  } catch {
    throw new Error('Cannot reach application API proxy at /api. Make sure frontend server is running.');
  }

  if (!response.ok) {
    const body = (await response.json().catch(() => ({
      error: 'Unexpected server error',
      code: 'UNEXPECTED_RESPONSE',
      retryable: false,
    }))) as ApiErrorBody;
    throw new ApiError(body);
  }

  return response.json() as Promise<T>;
}

export async function createProject(userId: string, name: string): Promise<{ id: string; name: string }> {
  return request('/api/projects', { method: 'POST', body: JSON.stringify({ userId, name }) });
}

export async function getProject(projectId: string): Promise<any> {
  return request(`/api/projects/${projectId}`, { method: 'GET' });
}

export async function initUpload(projectId: string, filename: string, totalSize: number) {
  return request<{ sessionId: string; uploadId: string; key: string; chunkSize: number; partsCount: number }>(`/api/projects/${projectId}/upload`, {
    method: 'POST',
    body: JSON.stringify({ filename, totalSize }),
  });
}

export async function getPartUploadUrl(projectId: string, sessionId: string, partNumber: number): Promise<string> {
  const response = await request<{ url: string }>(`/api/projects/${projectId}/upload/${sessionId}/part/${partNumber}`, { method: 'GET' });
  return response.url;
}

export async function completeUpload(projectId: string, payload: {
  sessionId: string;
  parts: Array<{ ETag: string; PartNumber: number }>;
  duration: number;
  resolutionW: number;
  resolutionH: number;
  fps: number;
  codec?: string;
}) {
  return request<{ sourceVideoId: string; processingJobId: string; immediateReady: boolean }>(`/api/projects/${projectId}/upload/complete`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function generateEdit(projectId: string, prompt: string): Promise<{ jobId: string; editId: string; version: number }> {
  return request(`/api/projects/${projectId}/edit`, { method: 'POST', body: JSON.stringify({ prompt }) });
}

export async function getEdit(editId: string): Promise<EditState> {
  return request(`/api/edits/${editId}`, { method: 'GET' });
}

export async function refineEdit(editId: string, payload: {
  prompt: string;
  operation: 'free_text' | 'more_energy' | 'slower_cinematic' | 'tighter_punchier' | 'different_opening' | 'better_ending' | 'remove_clip' | 'swap_clip' | 'extend_clip' | 'start_over';
  clipId?: string;
  extendBySeconds?: number;
}): Promise<{ jobId: string; editId: string; version: number }> {
  return request(`/api/edits/${editId}/refine`, { method: 'POST', body: JSON.stringify(payload) });
}

export async function getEditHistory(editId: string): Promise<{ projectId: string; versions: Array<{ editId: string; version: number; createdAt: string }> }> {
  return request(`/api/edits/${editId}/history`, { method: 'GET' });
}

export async function startExport(editId: string, format: string, burnMusic = false): Promise<{ exportId: string }> {
  return request(`/api/edits/${editId}/export`, { method: 'POST', body: JSON.stringify({ format, burnMusic }) });
}

export async function getExport(exportId: string): Promise<{ status: string; progress: number }> {
  return request(`/api/exports/${exportId}`, { method: 'GET' });
}

export { API_BASE };
