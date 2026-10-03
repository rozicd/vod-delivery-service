import httpx
import pytest
import respx

from delivery_service.config import settings
from delivery_service.services import playback as playback_service


@respx.mock
def test_get_playback_returns_highest_priority_rendition(s3_bucket, make_catalog_entry):
    respx.get(f"{settings.catalog_service_base_url}/catalog/u1").mock(
        return_value=httpx.Response(200, json=make_catalog_entry("u1"))
    )

    result = playback_service.get_playback("u1")

    assert result.upload_id == "u1"
    assert result.resolution == "1080p"
    assert result.url


@respx.mock
def test_get_playback_honors_requested_resolution(s3_bucket, make_catalog_entry):
    respx.get(f"{settings.catalog_service_base_url}/catalog/u1").mock(
        return_value=httpx.Response(200, json=make_catalog_entry("u1"))
    )

    result = playback_service.get_playback("u1", resolution="720p")

    assert result.resolution == "720p"


@respx.mock
def test_get_playback_raises_not_found_on_catalog_404(s3_bucket):
    respx.get(f"{settings.catalog_service_base_url}/catalog/missing").mock(
        return_value=httpx.Response(404)
    )

    with pytest.raises(playback_service.ContentNotFoundError):
        playback_service.get_playback("missing")


@respx.mock
def test_get_playback_raises_not_ready_when_processing(s3_bucket, make_catalog_entry):
    respx.get(f"{settings.catalog_service_base_url}/catalog/u1").mock(
        return_value=httpx.Response(200, json=make_catalog_entry("u1", availability_status="processing"))
    )

    with pytest.raises(playback_service.ContentNotReadyError) as exc_info:
        playback_service.get_playback("u1")

    assert exc_info.value.availability_status == "processing"


@respx.mock
def test_get_playback_raises_rendition_not_found_for_unknown_resolution(s3_bucket, make_catalog_entry):
    respx.get(f"{settings.catalog_service_base_url}/catalog/u1").mock(
        return_value=httpx.Response(200, json=make_catalog_entry("u1"))
    )

    with pytest.raises(playback_service.RenditionNotFoundError):
        playback_service.get_playback("u1", resolution="4k")


@respx.mock
def test_get_playback_raises_unavailable_on_catalog_timeout(s3_bucket):
    respx.get(f"{settings.catalog_service_base_url}/catalog/u1").mock(
        side_effect=httpx.ConnectTimeout
    )

    with pytest.raises(playback_service.CatalogServiceUnavailableError):
        playback_service.get_playback("u1")


@respx.mock
def test_get_playback_raises_presign_error_on_invalid_bucket(make_catalog_entry):
    # generate_presigned_url signs locally and never hits the network, so
    # network unavailability can't be used to trigger PresignError here.
    # An invalid bucket name makes botocore raise ParamValidationError (a
    # BotoCoreError subclass) during local param validation instead —
    # deterministic, no S3 mock needed.
    entry = make_catalog_entry(
        "u1",
        renditions=[
            {"resolution": "1080p", "s3_bucket": "", "s3_key": "u1/renditions/1080p/1080p.mp4", "content_type": "video/mp4"}
        ],
    )
    respx.get(f"{settings.catalog_service_base_url}/catalog/u1").mock(
        return_value=httpx.Response(200, json=entry)
    )

    with pytest.raises(playback_service.PresignError):
        playback_service.get_playback("u1")
