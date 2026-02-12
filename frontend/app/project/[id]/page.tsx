'use client';

import { useMemo, useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';

import { EditControls } from '@/components/editor/EditControls';
import { DebugInfoPanel } from '@/components/editor/DebugInfoPanel';
import { Header } from '@/components/layout/Header';
import { BackgroundImage } from '@/components/layout/BackgroundImage';
import { ProcessingOverlay } from '@/components/layout/ProcessingOverlay';
import { RefinementPanel } from '@/components/editor/RefinementPanel';
import { Timeline } from '@/components/editor/Timeline';
import { UploadPanel } from '@/components/editor/UploadPanel';
import { VideoPreview } from '@/components/editor/VideoPreview';
import { useSSE } from '@/hooks/useSSE';
import { useKeyboardShortcuts } from '@/hooks/useKeyboardShortcuts';
import { API_BASE, generateEdit, getEdit, getProject, refineEdit } from '@/lib/api';
import { useEditStore } from '@/stores/editStore';
import { useProcessingStore } from '@/stores/processingStore';
import { useUiStore } from '@/stores/uiStore';

interface ProjectPageProps {
  params: { id: string };
}

export default function ProjectPage({ params }: ProjectPageProps) {
  useKeyboardShortcuts();
  const [activeEditId, setActiveEditId] = useState<string | null>(null);

  const setEditState = useEditStore((s) => s.setEditState);
  const processing = useProcessingStore((s) => s.state);
  const setProcessing = useProcessingStore((s) => s.setState);
  const resetProcessing = useProcessingStore((s) => s.reset);

  const setUiState = useUiStore((s) => s.setRefinementState);
  const setPending = useUiStore((s) => s.setPendingChanges);

  const { data: projectData, refetch: refetchProject } = useQuery({
    queryKey: ['project', params.id],
    queryFn: () => getProject(params.id),
  });

  const editMutation = useMutation({
    mutationFn: (prompt: string) => generateEdit(params.id, prompt),
    onMutate: () => {
      setProcessing({ status: 'editing', progress: 0 });
    },
    onSuccess: async (result) => {
      setActiveEditId(result.editId);
      const state = await getEdit(result.editId);
      setEditState(state);
      setProcessing({ status: 'complete', editStateId: result.editId });
    },
    onError: (error) => {
      setProcessing({ status: 'error', message: error instanceof Error ? error.message : 'Edit generation failed', retryable: true });
    },
  });

  const refineMutation = useMutation({
    mutationFn: async ({
      operation,
      prompt,
    }: {
      operation:
        | 'free_text'
        | 'more_energy'
        | 'slower_cinematic'
        | 'tighter_punchier'
        | 'different_opening'
        | 'better_ending'
        | 'start_over';
      prompt: string;
    }) => {
      if (!activeEditId) throw new Error('No edit selected for refinement');
      return refineEdit(activeEditId, { operation, prompt });
    },
    onMutate: () => {
      setProcessing({ status: 'refining', progress: 0 });
      setUiState('PROCESSING');
    },
    onSuccess: async (result) => {
      setActiveEditId(result.editId);
      const state = await getEdit(result.editId);
      setEditState(state);
      setProcessing({ status: 'complete', editStateId: result.editId });
      setUiState('PREVIEW_READY');
      setPending(false);
    },
    onError: (error) => {
      setProcessing({ status: 'error', message: error instanceof Error ? error.message : 'Refinement failed', retryable: true });
      setUiState('IDLE');
    },
  });

  useSSE({
    url: `${API_BASE}/api/projects/${params.id}/source/status`,
    enabled: true,
    onMessage: async (payload) => {
      const data = payload as { step?: string; progress?: number; message?: string; status?: string };
      if (data.status === 'ready') {
        resetProcessing();
        await refetchProject();
        return;
      }
      if (typeof data.progress === 'number') {
        setProcessing({ status: 'analyzing', step: 'scoring', progress: data.progress });
      }
    },
  });

  useSSE({
    url: activeEditId ? `${API_BASE}/api/edits/${activeEditId}/progress` : '',
    enabled: Boolean(activeEditId),
    onMessage: (payload) => {
      const data = payload as { progress?: number; step?: string; status?: string };
      if (data.status === 'complete') {
        return;
      }
      if (typeof data.progress === 'number') {
        if (data.step === 'refining') setProcessing({ status: 'refining', progress: data.progress });
        if (data.step === 'editing') setProcessing({ status: 'editing', progress: data.progress });
      }
    },
    onReconnect: async () => {
      if (!activeEditId) return;
      const state = await getEdit(activeEditId);
      setEditState(state);
    },
  });

  const busy = useMemo(() => !['idle', 'complete', 'error'].includes(processing.status), [processing.status]);

  return (
    <main className='relative mx-auto min-h-screen max-w-6xl px-6 py-8'>
      <BackgroundImage imageUrl='https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=2000&q=80' />
      <div className='relative z-10'>
      <Header exportDisabled={busy} />
      <h1 className='text-3xl font-bold'>Editor Project</h1>
      <p className='mt-2 text-sm text-textSecondary'>Project ID: {params.id}</p>

      <div className='mt-8 grid grid-cols-1 gap-5 lg:grid-cols-2'>
        <VideoPreview onRetryInvalid={() => editMutation.reset()} />
        <EditControls
          disabled={busy}
          onGenerate={async (prompt) => {
            await editMutation.mutateAsync(prompt);
          }}
        />
      </div>

      <div className='mt-5'>
        <UploadPanel projectId={params.id} />
      </div>

      <div className='mt-5'>
        <Timeline />
      </div>

      <div className='mt-5'>
        <RefinementPanel
          disabled={busy || !activeEditId}
          onApply={async (operation, prompt) => {
            await refineMutation.mutateAsync({ operation, prompt });
          }}
        />
      </div>

      <div className='mt-4 text-sm text-textSecondary'>
        Processing: {processing.status}
        {processing.status !== 'idle' && processing.status !== 'complete' && processing.status !== 'error' && ' (controls disabled)'}
      </div>

      {projectData?.sourceVideo && (
        <p className='mt-2 text-xs text-textSecondary'>
          Source status: {projectData.sourceVideo.status} | Duration: {projectData.sourceVideo.duration}s
        </p>
      )}
      <DebugInfoPanel editId={activeEditId} />
      {busy && <ProcessingOverlay message='Processing edit request...' />}
      </div>
    </main>
  );
}
