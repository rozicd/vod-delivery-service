import httpx
import respx
from fastapi.testclient import TestClient

from delivery_service.config import settings
from delivery_service.main import app

client = TestClient(app)


@respx.mock
def test_playback_returns_200(s3_bucket, make_catalog_entry):
    respx.get(f"{settings.catalog_service_base_url}/catalog/u1").mock(
        return_value=httpx.Response(200, json=make_catalog_entry("u1"))
    )

    response = client.get("/content/u1/playback")

    assert response.status_code == 200
    body = response.json()
    assert body["upload_id"] == "u1"
    assert body["resolution"] == "1080p"


@respx.mock
def test_playback_returns_404_when_catalog_entry_missing(s3_bucket):
    respx.get(f"{settings.catalog_service_base_url}/catalog/missing").mock(
        return_value=httpx.Response(404)
    )

    response = client.get("/content/missing/playback")

    assert response.status_code == 404


@respx.mock
def test_playback_returns_409_when_not_ready(s3_bucket, make_catalog_entry):
    respx.get(f"{settings.catalog_service_base_url}/catalog/u1").mock(
        return_value=httpx.Response(200, json=make_catalog_entry("u1", availability_status="processing"))
    )

    response = client.get("/content/u1/playback")

    assert response.status_code == 409
    assert response.json()["detail"]["availability_status"] == "processing"


@respx.mock
def test_playback_returns_404_for_unknown_resolution(s3_bucket, make_catalog_entry):
    respx.get(f"{settings.catalog_service_base_url}/catalog/u1").mock(
        return_value=httpx.Response(200, json=make_catalog_entry("u1"))
    )

    response = client.get("/content/u1/playback", params={"resolution": "4k"})

    assert response.status_code == 404


@respx.mock
def test_playback_returns_502_when_catalog_unreachable(s3_bucket):
    respx.get(f"{settings.catalog_service_base_url}/catalog/u1").mock(side_effect=httpx.ConnectTimeout)

    response = client.get("/content/u1/playback")

    assert response.status_code == 502
