import httpx
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from delivery_service.clients.aws import get_s3_client
from delivery_service.clients.catalog import get_catalog_client
from delivery_service.config import settings

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
def liveness() -> dict:
    """Process is up. No dependency checks — used for restart decisions."""
    return {"status": "ok"}


@router.get("/ready")
def readiness() -> JSONResponse:
    """Process can serve traffic — checks that S3 and catalog-service are
    both reachable, since a playback lookup needs both."""
    checks = {"s3": _check_s3(), "catalog_service": _check_catalog_service()}
    healthy = all(checks.values())
    return JSONResponse(
        status_code=200 if healthy else 503,
        content={"status": "ok" if healthy else "degraded", "checks": checks},
    )


def _check_s3() -> bool:
    try:
        get_s3_client().head_bucket(Bucket=settings.s3_bucket_name)
        return True
    except (BotoCoreError, ClientError):
        return False


def _check_catalog_service() -> bool:
    try:
        response = get_catalog_client().get("/health/live")
        return response.status_code == 200
    except httpx.HTTPError:
        return False
