import logging

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import get_db_session

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
def health_check():
    """Liveness: o processo está de pé (usado pelo Render e para acordar a API)."""
    return {"status": "ok"}


@router.get("/ready")
def readiness_check(db: Session = Depends(get_db_session)):
    """Readiness: a API consegue falar com o banco."""
    try:
        db.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001 - qualquer falha de banco = não pronto
        logger.exception("Banco indisponível no readiness check")
        return JSONResponse(status_code=503, content={"status": "error", "database": "unavailable"})
    return {"status": "ok", "database": "ok"}
