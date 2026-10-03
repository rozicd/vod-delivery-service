from fastapi import APIRouter, HTTPException, status

from delivery_service.schemas import PlaybackResponse
from delivery_service.services import playback as playback_service

router = APIRouter(prefix="/content", tags=["playback"])


@router.get("/{upload_id}/playback", response_model=PlaybackResponse)
def get_playback(upload_id: str, resolution: str | None = None) -> PlaybackResponse:
    try:
        return playback_service.get_playback(upload_id, resolution=resolution)
    except playback_service.ContentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except playback_service.RenditionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except playback_service.ContentNotReadyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"detail": "content not ready", "availability_status": exc.availability_status},
        ) from exc
    except playback_service.CatalogServiceUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except playback_service.PresignError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
