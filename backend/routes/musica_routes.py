
import logging

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from core.rate_limit import limitar_requisicoes
from routes.auth_routes import obter_usuario_autenticado
from services import musica_service

router = APIRouter()
logger = logging.getLogger(__name__)

MENSAGEM_ERRO_INESPERADO = "Erro interno ao processar a solicitação."


class CriarMusicaRequest(BaseModel):
    nome: str = Field(min_length=1, max_length=200)
    autor: str = Field(min_length=1, max_length=200)
    letra: str = Field(min_length=1, max_length=100_000)


@router.get("/musicas/por-ids")
def buscar_musicas_por_ids(ids: list[int] = Query(default=[])):
    try:
        return {
            "musicas": musica_service.buscar_musicas_por_ids(ids)
        }
    except Exception:
        logger.exception("Erro inesperado em GET /musicas/por-ids")
        raise HTTPException(status_code=500, detail=MENSAGEM_ERRO_INESPERADO)


@router.get("/musicas/exata")
def buscar_musica_exata(nome: str, autor: str):
    try:
        musica = musica_service.buscar_musica_exata(nome, autor)
        return {"musica": musica}
    except Exception:
        logger.exception("Erro inesperado em GET /musicas/exata")
        raise HTTPException(status_code=500, detail=MENSAGEM_ERRO_INESPERADO)


@router.post("/musicas")
def criar_musica(
    req: CriarMusicaRequest,
    request: Request,
    usuario: dict = Depends(obter_usuario_autenticado),
):
    limitar_requisicoes(request, "criar-musica", 10, 60 * 60)
    try:
        musica = musica_service.criar_musica(
            nome=req.nome,
            autor=req.autor,
            letra=req.letra,
        )
        return {"musica": musica}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        logger.exception("Erro inesperado em POST /musicas")
        raise HTTPException(status_code=500, detail=MENSAGEM_ERRO_INESPERADO)


@router.get("/musicas/{musica_id}/midis")
def buscar_arquivos_midi(musica_id: int):
    try:
        return {
            "midis": musica_service.buscar_arquivos_midi_por_musica(musica_id)
        }
    except Exception:
        logger.exception("Erro inesperado ao buscar arquivos MIDI")
        raise HTTPException(status_code=500, detail=MENSAGEM_ERRO_INESPERADO)


@router.get("/midis/avaliacoes")
def buscar_avaliacoes_midi(ids: list[int] = Query(default=[])):
    try:
        return {
            "avaliacoes": musica_service.buscar_avaliacoes_midi(ids)
        }
    except Exception:
        logger.exception("Erro inesperado em GET /midis/avaliacoes")
        raise HTTPException(status_code=500, detail=MENSAGEM_ERRO_INESPERADO)


@router.post("/musicas/{musica_id}/midis")
async def enviar_arquivo_midi(
    musica_id: int,
    request: Request,
    arquivo: UploadFile = File(...),
    usuario: dict = Depends(obter_usuario_autenticado),
):
    try:
        limitar_requisicoes(request, "upload-midi", 20, 60 * 60)
        midi = await run_in_threadpool(
            musica_service.upload_arquivo_midi,
            musica_id=musica_id,
            arquivo=arquivo,
        )
        return {"midi": midi}
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        logger.exception("Erro inesperado ao enviar arquivo MIDI")
        raise HTTPException(status_code=500, detail=MENSAGEM_ERRO_INESPERADO)
    finally:
        await arquivo.close()
