from fastapi import FastAPI, Request
from fastapi.exceptions import HTTPException as FastAPIHTTPException
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import OperationalError

from backend.routes.projects import router as projects_router
from backend.routes.edits import router as edits_router
from backend.routes.music import router as music_router
from backend.routes.exports import router as exports_router
from backend.utils.logging import configure_logging
from backend.utils.sse import sse_stream

configure_logging()

app = FastAPI(title='AI Cinematic Editor API', version='1.0.0')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

app.include_router(projects_router)
app.include_router(edits_router)
app.include_router(music_router)
app.include_router(exports_router)


@app.get('/api/health')
async def health():
    return {'status': 'ok'}


@app.get('/api/projects/{project_id}/source/status')
async def source_status_stream(project_id: str):
    channel = f'project:{project_id}:source'
    return StreamingResponse(sse_stream(channel), media_type='text/event-stream')


@app.get('/api/edits/{edit_id}/progress')
async def edit_progress_stream(edit_id: str):
    channel = f'edit:{edit_id}:progress'
    return StreamingResponse(sse_stream(channel), media_type='text/event-stream')


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    if isinstance(exc, FastAPIHTTPException):
        detail = exc.detail if isinstance(exc.detail, dict) else {
            'error': str(exc.detail),
            'code': 'HTTP_EXCEPTION',
            'retryable': False,
        }
        return JSONResponse(status_code=exc.status_code, content=detail)

    if isinstance(exc, AssertionError):
        return JSONResponse(
            status_code=500,
            content={
                'error': 'Processing assertion failed',
                'code': 'ASSERT_FAIL',
                'details': str(exc),
                'retryable': False,
            },
        )

    if isinstance(exc, OperationalError):
        return JSONResponse(
            status_code=503,
            content={
                'error': 'Database is unavailable',
                'code': 'DATABASE_UNAVAILABLE',
                'details': str(exc),
                'retryable': True,
            },
        )

    return JSONResponse(
        status_code=500,
        content={
            'error': 'Unexpected server error',
            'code': 'UNEXPECTED_ERROR',
            'details': str(exc),
            'retryable': False,
        },
    )
