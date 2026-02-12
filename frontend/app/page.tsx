'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { createProject } from '@/lib/api';

export default function HomePage() {
  const [name, setName] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const router = useRouter();

  async function handleCreateProject() {
    if (!name.trim() || loading) return;
    setLoading(true);
    setError(null);
    try {
      const project = await createProject('00000000-0000-0000-0000-000000000001', name.trim());
      router.push(`/project/${project.id}`);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Project creation failed';
      if (message.includes('Cannot reach application API proxy')) {
        setError(`${message} (expected same-origin /api route)`);
      } else {
        setError(message);
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className='mx-auto flex min-h-screen max-w-3xl flex-col justify-center px-6'>
      <h1 className='text-4xl font-bold'>Create Project</h1>
      <p className='mt-3 text-sm text-textSecondary'>Start a new short-form editing project.</p>
      <div className='mt-8 flex gap-3'>
        <input
          className='w-full rounded-md border border-white/10 bg-bgSecondary px-4 py-3'
          placeholder='Project name'
          value={name}
          onChange={(e) => setName(e.target.value)}
          disabled={loading}
        />
        <button
          className='rounded-md bg-accentPrimary px-4 py-3 font-semibold text-black disabled:opacity-50'
          onClick={handleCreateProject}
          disabled={loading}
        >
          {loading ? 'Creating...' : 'Create'}
        </button>
      </div>
      {error && <p className='mt-3 text-sm text-accentDanger'>{error}</p>}
    </main>
  );
}
