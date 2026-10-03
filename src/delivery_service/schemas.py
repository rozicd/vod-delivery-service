from datetime import datetime

from pydantic import BaseModel

# Priority order used when the caller doesn't request a specific resolution —
# highest quality available wins. Not exhaustive of every resolution
# transcoding-service might ever produce; anything outside this list is only
# reachable by requesting it explicitly via ?resolution=.
RESOLUTION_PRIORITY = ["1080p", "720p", "480p", "360p"]


class RenditionRef(BaseModel):
    """Mirrors catalog-service's RenditionRef — only the fields this service
    reads from the catalog-service response. Duplicated deliberately rather
    than imported: these are separate repos/services, not a shared package."""

    resolution: str
    s3_bucket: str
    s3_key: str
    content_type: str


class CatalogEntry(BaseModel):
    """Mirrors catalog-service's CatalogEntry, trimmed to the fields this
    service actually reads (availability_status, renditions) — see
    RenditionRef docstring."""

    upload_id: str
    availability_status: str
    renditions: list[RenditionRef] = []


class PlaybackResponse(BaseModel):
    upload_id: str
    resolution: str
    url: str
    expires_at: datetime
