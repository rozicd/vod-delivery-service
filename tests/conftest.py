import pytest
from moto import mock_aws

from delivery_service.clients.aws import get_s3_client
from delivery_service.config import settings


@pytest.fixture
def s3_bucket():
    # Same reasoning as catalog-service's dynamodb_table fixture: moto only
    # intercepts calls to real AWS endpoints, so a client built against
    # settings.aws_endpoint_url (LocalStack) would bypass it and hang. Clear
    # the endpoint for the duration of the test and drop the cached client
    # since it's an lru_cache'd singleton that may already be built.
    original_endpoint_url = settings.aws_endpoint_url
    settings.aws_endpoint_url = None
    get_s3_client.cache_clear()

    with mock_aws():
        client = get_s3_client()
        client.create_bucket(
            Bucket=settings.s3_bucket_name,
            CreateBucketConfiguration={"LocationConstraint": settings.aws_region},
        )
        yield client

    settings.aws_endpoint_url = original_endpoint_url
    get_s3_client.cache_clear()


@pytest.fixture
def make_catalog_entry():
    """Factory for a catalog-service GET /catalog/{upload_id} JSON body, as
    consumed by delivery_service.schemas.CatalogEntry."""

    def _make(
        upload_id: str = "u1",
        *,
        availability_status: str = "ready",
        renditions: list[dict] | None = None,
    ) -> dict:
        default_renditions = [
            {
                "resolution": "1080p",
                "s3_bucket": settings.s3_bucket_name,
                "s3_key": f"{upload_id}/renditions/1080p/1080p.mp4",
                "content_type": "video/mp4",
            },
            {
                "resolution": "720p",
                "s3_bucket": settings.s3_bucket_name,
                "s3_key": f"{upload_id}/renditions/720p/720p.mp4",
                "content_type": "video/mp4",
            },
        ]
        return {
            "upload_id": upload_id,
            "availability_status": availability_status,
            "renditions": renditions if renditions is not None else default_renditions,
        }

    return _make
