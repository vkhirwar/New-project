'use client';

import { useEffect, useMemo, useState } from 'react';
import { completeUpload, getPartUploadUrl, getProject, initUpload } from '@/lib/api';
import { API_BASE } from '@/lib/api';
import { useSSE } from '@/hooks/useSSE';

const MAX_BYTES = 2 * 1024 * 1024 * 1024;
const ALLOWED_EXTENSIONS = ['mp4', 'mov', 'mkv', 'webm', 'avi'];
const SUPPORTED_VIDEO_CODECS = new Set(['h264', 'hevc', 'av1', 'mpeg4']);
const PROCESSING_POLL_INTERVAL_MS = 2000;
const PROCESSING_TIMEOUT_MS = 5 * 60 * 1000;

interface UploadPanelProps {
  projectId: string;
}

async function getMediaInfo(file: File): Promise<{ codec?: string; duration?: number; width?: number; height?: number; fps?: number }> {
  const objectUrl = URL.createObjectURL(file);
  try {
    const metadata = await new Promise<{ duration: number; width: number; height: number }>((resolve, reject) => {
      const video = document.createElement('video');
      video.preload = 'metadata';
      video.src = objectUrl;
      video.onloadedmetadata = () => {
        resolve({ duration: video.duration, width: video.videoWidth, height: video.videoHeight });
      };
      video.onerror = () => reject(new Error('Unable to read video metadata'));
    });

    return {
      codec: undefined,
      duration: Number.isFinite(metadata.duration) ? metadata.duration : 0,
      width: metadata.width || 1920,
      height: metadata.height || 1080,
      fps: 30,
    };
  } catch {
    return {};
  } finally {
    URL.revokeObjectURL(objectUrl);
  }
}

function extensionOf(file: File): string {
  const parts = file.name.split('.');
  return parts[parts.length - 1]?.toLowerCase() ?? '';
}

async function uploadChunkWithRetry(url: string, chunk: Blob, maxRetries = 3): Promise<string> {
  let attempt = 0;
  let lastError: Error | null = null;

  while (attempt < maxRetries) {
    try {
      const response = await fetch(url, {
        method: 'PUT',
        body: chunk,
        headers: { 'Content-Type': 'application/octet-stream' },
      });
      if (!response.ok) {
        throw new Error(`Chunk upload failed with status ${response.status}`);
      }
      const eTag = response.headers.get('ETag');
      if (!eTag) {
        throw new Error('Chunk upload missing ETag');
      }
      return eTag.replaceAll('"', '');
    } catch (error) {
      lastError = error instanceof Error ? error : new Error('Unknown chunk upload error');
      attempt += 1;
      if (attempt >= maxRetries) break;
      const delay = 2 ** (attempt - 1) * 500;
      await new Promise((resolve) => window.setTimeout(resolve, delay));
    }
  }

  throw lastError ?? new Error('Chunk upload failed');
}

export function UploadPanel({ projectId }: UploadPanelProps) {
  const [files, setFiles] = useState<File[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [processingMessage, setProcessingMessage] = useState('');
  const [activeFileName, setActiveFileName] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [processingStartedAt, setProcessingStartedAt] = useState<number | null>(null);

  useSSE({
    url: `${API_BASE}/api/projects/${projectId}/source/status`,
    enabled: isProcessing,
    onMessage: (payload) => {
      const data = payload as { message?: string; status?: string };
      setProcessingMessage(data.message ?? 'Processing...');
      if (data.status === 'ready') {
        setIsProcessing(false);
        setProcessingStartedAt(null);
      }
    },
  });

  useEffect(() => {
    if (!isProcessing || processingStartedAt === null) return;

    let cancelled = false;
    let timer: number | undefined;

    const pollStatus = async () => {
      if (cancelled) return;
      try {
        const project = await getProject(projectId);
        const status = project?.sourceVideo?.status;
        if (status === 'ready') {
          setProcessingMessage('Source ready');
          setIsProcessing(false);
          setProcessingStartedAt(null);
          return;
        }
        if (status === 'failed') {
          setError('Source processing failed. Please retry upload.');
          setIsProcessing(false);
          setProcessingStartedAt(null);
          return;
        }
      } catch {
        // Keep waiting; SSE may still provide progress events.
      }

      if (Date.now() - processingStartedAt >= PROCESSING_TIMEOUT_MS) {
        setError('Processing is taking longer than expected. Please refresh and check source status.');
        setIsProcessing(false);
        setProcessingStartedAt(null);
        return;
      }

      timer = window.setTimeout(pollStatus, PROCESSING_POLL_INTERVAL_MS);
    };

    timer = window.setTimeout(pollStatus, PROCESSING_POLL_INTERVAL_MS);
    return () => {
      cancelled = true;
      if (timer) window.clearTimeout(timer);
    };
  }, [isProcessing, processingStartedAt, projectId]);

  const progressLabel = useMemo(() => {
    if (uploading) {
      if (activeFileName) {
        return `Uploading ${activeFileName}... ${uploadProgress.toFixed(0)}%`;
      }
      return `Uploading... ${uploadProgress.toFixed(0)}%`;
    }
    if (isProcessing) return processingMessage || 'Processing source...';
    return 'Ready';
  }, [activeFileName, isProcessing, processingMessage, uploadProgress, uploading]);

  async function handleUpload() {
    if (files.length === 0 || uploading || isProcessing) return;

    setError(null);
    setUploading(true);
    setUploadProgress(0);

    try {
      const totalFiles = files.length;
      const failedFiles: string[] = [];
      let requiresProcessing = false;

      for (let fileIndex = 0; fileIndex < totalFiles; fileIndex += 1) {
        const file = files[fileIndex];
        setActiveFileName(file.name);

        try {
          const ext = extensionOf(file);
          if (!ALLOWED_EXTENSIONS.includes(ext)) {
            throw new Error(`Unsupported file format .${ext}. Supported formats: ${ALLOWED_EXTENSIONS.join(', ')}`);
          }
          if (file.size > MAX_BYTES) {
            throw new Error('File exceeds the 2GB limit');
          }

          const mediaInfo = await getMediaInfo(file);
          if (mediaInfo.codec && !SUPPORTED_VIDEO_CODECS.has(mediaInfo.codec)) {
            throw new Error(`This file uses the ${mediaInfo.codec.toUpperCase()} codec which we don't support yet`);
          }

          const init = await initUpload(projectId, file.name, file.size);
          const parts: Array<{ ETag: string; PartNumber: number }> = [];

          for (let part = 1; part <= init.partsCount; part += 1) {
            const partStart = (part - 1) * init.chunkSize;
            const partEnd = Math.min(partStart + init.chunkSize, file.size);
            const chunk = file.slice(partStart, partEnd);
            const url = await getPartUploadUrl(projectId, init.sessionId, part);
            const eTag = await uploadChunkWithRetry(url, chunk, 3);
            parts.push({ ETag: eTag, PartNumber: part });
            const fileProgress = part / init.partsCount;
            const totalProgress = ((fileIndex + fileProgress) / totalFiles) * 100;
            setUploadProgress(totalProgress);
          }

          const completion = await completeUpload(projectId, {
            sessionId: init.sessionId,
            parts,
            duration: mediaInfo.duration ?? 0,
            resolutionW: mediaInfo.width ?? 1920,
            resolutionH: mediaInfo.height ?? 1080,
            fps: mediaInfo.fps ?? 30,
            codec: mediaInfo.codec,
          });
          requiresProcessing = requiresProcessing || !completion.immediateReady;

          setUploadProgress(((fileIndex + 1) / totalFiles) * 100);
        } catch (fileError) {
          const detail = fileError instanceof Error ? fileError.message : 'upload failed';
          failedFiles.push(`${file.name} (${detail})`);
        }
      }

      if (failedFiles.length > 0) {
        throw new Error(`Failed to upload: ${failedFiles.join(', ')}`);
      }

      setFiles([]);
      setActiveFileName(null);
      if (requiresProcessing) {
        setProcessingMessage('Processing source...');
        setProcessingStartedAt(Date.now());
      } else {
        setProcessingMessage('Source ready');
        setProcessingStartedAt(null);
      }
      setIsProcessing(requiresProcessing);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
    } finally {
      setActiveFileName(null);
      setUploading(false);
    }
  }

  return (
    <section className='rounded-xl border border-white/10 bg-bgSecondary p-5'>
      <h2 className='text-xl font-semibold'>Upload Source Video</h2>
      <p className='mt-2 text-sm text-textSecondary'>Chunked multipart upload with resumable session state.</p>

      <input
        type='file'
        multiple
        accept='.mp4,.mov,.mkv,.webm,.avi'
        className='mt-4 block w-full text-sm'
        onChange={(e) => setFiles(Array.from(e.target.files ?? []))}
        disabled={uploading || isProcessing}
      />
      {files.length > 0 && <p className='mt-2 text-xs text-textSecondary'>{files.length} file(s) selected</p>}

      <button
        className='mt-4 rounded-md bg-accentPrimary px-4 py-2 font-semibold text-black disabled:opacity-50'
        disabled={files.length === 0 || uploading || isProcessing}
        onClick={handleUpload}
      >
        {uploading ? 'Uploading...' : 'Start Upload'}
      </button>

      <p className='mt-3 text-sm text-textSecondary'>{progressLabel}</p>
      {error && <p className='mt-2 text-sm text-accentDanger'>{error}</p>}
    </section>
  );
}
