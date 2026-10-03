import logging
from datetime import datetime, timedelta, timezone

import httpx
from botocore.exceptions import BotoCoreError, ClientError

from delivery_service.clients.aws import get_presign_s3_client
from delivery_service.clients.catalog import get_catalog_client
from delivery_service.config import settings
from delivery_service.schemas import RESOLUTION_PRIORITY, CatalogEntry, PlaybackResponse, RenditionRef

logger = logging.getLogger(__name__)


class ContentNotFoundError(Exception):
    """No catalog entry exists for this upload_id."""


class ContentNotReadyError(Exception):
    """A catalog entry exists but availability_status != 'ready'."""

    def __init__(self, availability_status: str):
        self.availability_status = availability_status
        super().__init__(f"content not ready: {availability_status}")


class RenditionNotFoundError(Exception):
    """The entry is ready, but no rendition matches the request (either the
    requested resolution doesn't exist, or none of RESOLUTION_PRIORITY do)."""


class CatalogServiceUnavailableError(Exception):
    """catalog-service was unreachable, timed out, or returned an
    unexpected non-2xx/non-404 status."""


class PresignError(Exception):
    """S3 refused to generate a presigned URL for the selected rendition."""


def get_playback(upload_id: str, resolution: str | None = None) -> PlaybackResponse:
    entry = _fetch_catalog_entry(upload_id)

    if entry.availability_status != "ready":
        raise ContentNotReadyError(entry.availability_status)

    rendition = _select_rendition(entry.renditions, resolution)

    try:
        url = get_presign_s3_client().generate_presigned_url(
            "get_object",
            Params={"Bucket": rendition.s3_bucket, "Key": rendition.s3_key},
            ExpiresIn=settings.presigned_url_expires_in_seconds,
        )
    except (BotoCoreError, ClientError) as exc:
        logger.exception("failed to presign rendition %s for upload %s", rendition.resolution, upload_id)
        raise PresignError("failed to generate playback URL") from exc

    expires_at = datetime.now(timezone.utc) + timedelta(seconds=settings.presigned_url_expires_in_seconds)
    return PlaybackResponse(
        upload_id=upload_id,
        resolution=rendition.resolution,
        url=url,
        expires_at=expires_at,
    )


def _fetch_catalog_entry(upload_id: str) -> CatalogEntry:
    try:
        response = get_catalog_client().get(f"/catalog/{upload_id}")
    except httpx.HTTPError as exc:
        logger.exception("catalog-service unreachable for upload %s", upload_id)
        raise CatalogServiceUnavailableError("catalog-service unreachable") from exc

    if response.status_code == 404:
        raise ContentNotFoundError(f"no catalog entry for {upload_id}")
    if response.status_code != 200:
        logger.error(
            "catalog-service returned unexpected status %s for upload %s", response.status_code, upload_id
        )
        raise CatalogServiceUnavailableError(f"catalog-service returned {response.status_code}")

    return CatalogEntry.model_validate(response.json())


def _select_rendition(renditions: list[RenditionRef], resolution: str | None) -> RenditionRef:
    by_resolution = {r.resolution: r for r in renditions}

    if resolution is not None:
        rendition = by_resolution.get(resolution)
        if rendition is None:
            raise RenditionNotFoundError(f"resolution {resolution} not available")
        return rendition

    for candidate in RESOLUTION_PRIORITY:
        if candidate in by_resolution:
            return by_resolution[candidate]

    raise RenditionNotFoundError("no rendition available")
