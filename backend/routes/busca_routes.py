
import logging

from fastapi import APIRouter, HTTPException

from services import busca_service

router = APIRouter()
logger = logging.getLogger(__name__)

MENSAGEM_ERRO_INESPERADO = "Erro interno ao processar a solicitação."


@router.get("/busca/musicas")
async def listar_musicas():
    try:
        return {"musicas": busca_service.listar_musicas()}
    except Exception:
        logger.exception("Erro inesperado em GET /busca/musicas")
        raise HTTPException(status_code=500, detail=MENSAGEM_ERRO_INESPERADO)


@router.get("/busca/usuarios")
async def listar_usuarios():
    try:
        return {"usuarios": busca_service.listar_usuarios()}
    except Exception:
        logger.exception("Erro inesperado em GET /busca/usuarios")
        raise HTTPException(status_code=500, detail=MENSAGEM_ERRO_INESPERADO)
