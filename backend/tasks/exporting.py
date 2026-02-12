from backend.tasks.celery_app import celery_app


@celery_app.task(name='exporting.render')
def render_export_task(edit_id: str, format_name: str) -> dict:
    return {'edit_id': edit_id, 'format': format_name}
