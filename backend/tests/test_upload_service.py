import pytest

from backend.services.upload import UploadService


class FakeRedis:
    def __init__(self):
        self.data = {}

    def setex(self, key, ttl, value):
        self.data[key] = value

    def get(self, key):
        return self.data.get(key)

    def delete(self, key):
        self.data.pop(key, None)


class FakeS3:
    def create_multipart_upload(self, Bucket, Key):
        return {'UploadId': 'upload-1'}

    def generate_presigned_url(self, operation_name, Params, ExpiresIn):
        return f"https://example.com/{Params['PartNumber']}"

    def complete_multipart_upload(self, Bucket, Key, UploadId, MultipartUpload):
        return {'ETag': 'abc', 'Location': 'https://example.com/uploaded'}


@pytest.fixture
def service():
    svc = UploadService.__new__(UploadService)
    svc.settings = type('Settings', (), {
        'upload_chunk_size_bytes': 5 * 1024 * 1024,
        'upload_max_bytes': 2 * 1024 * 1024 * 1024,
        's3_bucket': 'test-bucket'
    })()
    svc.s3 = FakeS3()
    svc.redis = FakeRedis()
    return svc


def test_initiate_upload_persists_session(service):
    session = service.initiate_multipart_upload('project-1', 'clip.mp4', 12 * 1024 * 1024)
    assert session.parts_count == 3
    assert service.redis.get(service._redis_session_key(session.session_id)) is not None


def test_rejects_extension(service):
    with pytest.raises(AssertionError):
        service.initiate_multipart_upload('project-1', 'clip.exe', 1024)


def test_part_url_requires_valid_part(service):
    session = service.initiate_multipart_upload('project-1', 'clip.mp4', 6 * 1024 * 1024)
    with pytest.raises(AssertionError):
        service.generate_part_url(session.session_id, 5)
