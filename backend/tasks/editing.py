from backend.tasks.celery_app import celery_app


@celery_app.task(name='editing.generate')
def generate_edit_task(project_id: str, prompt: str) -> dict:
    return {'project_id': project_id, 'prompt': prompt}
