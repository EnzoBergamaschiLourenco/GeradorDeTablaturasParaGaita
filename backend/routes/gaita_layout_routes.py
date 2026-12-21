
import logging

from fastapi import APIRouter, HTTPException

from services import gaita_layout_service

router = APIRouter()
logger = logging.getLogger(__name__)

MENSAGEM_ERRO_INESPERADO = "Erro interno ao processar a solicitação."


@router.get("/layouts-gaita/tons")
async def buscar_tons(tipo: str = ""):
    try:
        tons = gaita_layout_service.buscar_tons_por_tipo(tipo)
        return {"tons": tons}
    except Exception:
        logger.exception("Erro inesperado em GET /layouts-gaita/tons")
        raise HTTPException(status_code=500, detail=MENSAGEM_ERRO_INESPERADO)


@router.get("/layouts-gaita/por-tom")
async def buscar_layout(tom: str, tipo: str):
    try:
        layout = gaita_layout_service.buscar_layout_por_tom_tipo(
            tom=tom,
            tipo=tipo,
        )
        return {"layout": layout}
    except Exception:
        logger.exception("Erro inesperado em GET /layouts-gaita/por-tom")
        raise HTTPException(status_code=500, detail=MENSAGEM_ERRO_INESPERADO)
