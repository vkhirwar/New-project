import type { NextRequest } from 'next/server';

export const runtime = 'nodejs';
export const dynamic = 'force-dynamic';

const BACKEND_API_URL = process.env.BACKEND_API_URL ?? 'http://127.0.0.1:8000';

function buildUpstreamUrl(request: NextRequest, pathParts: string[]): URL {
  const incoming = new URL(request.url);
  const upstream = new URL(`/api/${pathParts.join('/')}`, BACKEND_API_URL);
  upstream.search = incoming.search;
  return upstream;
}

function forwardableHeaders(headers: Headers): Headers {
  const nextHeaders = new Headers(headers);
  nextHeaders.delete('host');
  nextHeaders.delete('connection');
  nextHeaders.delete('content-length');
  return nextHeaders;
}

async function proxy(request: NextRequest, pathParts: string[]): Promise<Response> {
  const upstreamUrl = buildUpstreamUrl(request, pathParts);

  try {
    const body =
      request.method === 'GET' || request.method === 'HEAD' ? undefined : Buffer.from(await request.arrayBuffer());

    const upstreamResponse = await fetch(upstreamUrl, {
      method: request.method,
      headers: forwardableHeaders(request.headers),
      body,
      cache: 'no-store',
    });

    return new Response(upstreamResponse.body, {
      status: upstreamResponse.status,
      statusText: upstreamResponse.statusText,
      headers: upstreamResponse.headers,
    });
  } catch (error) {
    return Response.json(
      {
        error: 'Backend is unreachable from frontend proxy',
        code: 'BACKEND_UNREACHABLE',
        details: error instanceof Error ? error.message : 'Unknown proxy error',
        retryable: true,
      },
      { status: 503 }
    );
  }
}

export async function GET(request: NextRequest, context: { params: { path: string[] } }) {
  return proxy(request, context.params.path);
}

export async function POST(request: NextRequest, context: { params: { path: string[] } }) {
  return proxy(request, context.params.path);
}

export async function PUT(request: NextRequest, context: { params: { path: string[] } }) {
  return proxy(request, context.params.path);
}

export async function PATCH(request: NextRequest, context: { params: { path: string[] } }) {
  return proxy(request, context.params.path);
}

export async function DELETE(request: NextRequest, context: { params: { path: string[] } }) {
  return proxy(request, context.params.path);
}

export async function OPTIONS(request: NextRequest, context: { params: { path: string[] } }) {
  return proxy(request, context.params.path);
}
