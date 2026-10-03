from functools import lru_cache

import httpx

from delivery_service.config import settings


@lru_cache
def get_catalog_client() -> httpx.Client:
    """Synchronous HTTP client for catalog-service — the one legitimate
    synchronous cross-service call in this system (a read-time lookup, not
    a state-propagating write; see root CLAUDE.md's Inter-Service
    Communication Convention). Short timeout, same fail-fast reasoning as
    the AWS clients' Config in clients/aws.py: this is on the request path
    for every playback lookup, it must not hang.
    """
    return httpx.Client(
        base_url=settings.catalog_service_base_url,
        timeout=settings.catalog_service_timeout_seconds,
    )
