'use client';

import { useEffect, useRef } from 'react';

interface SSEOptions {
  url: string;
  onMessage: (payload: unknown) => void;
  onOpen?: () => void;
  onError?: (error: Event) => void;
  onReconnect?: () => Promise<void>;
  enabled?: boolean;
}

export function useSSE({ url, onMessage, onOpen, onError, onReconnect, enabled = true }: SSEOptions): void {
  const retryRef = useRef(0);
  const sourceRef = useRef<EventSource | null>(null);

  useEffect(() => {
    if (!enabled) return;

    let cancelled = false;

    const connect = () => {
      if (cancelled) return;
      const source = new EventSource(url);
      sourceRef.current = source;

      source.onopen = () => {
        retryRef.current = 0;
        onOpen?.();
      };

      source.onmessage = async (event) => {
        if (event.data === '{}') return;
        try {
          onMessage(JSON.parse(event.data));
        } catch {
          onMessage(event.data);
        }
      };

      source.onerror = async (event) => {
        source.close();
        onError?.(event);
        await onReconnect?.();

        const retry = Math.min(30000, 1000 * (2 ** retryRef.current));
        retryRef.current += 1;
        window.setTimeout(connect, retry);
      };
    };

    connect();

    return () => {
      cancelled = true;
      sourceRef.current?.close();
    };
  }, [enabled, onError, onMessage, onOpen, onReconnect, url]);
}
