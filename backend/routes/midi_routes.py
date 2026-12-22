import logging
import os
import json
from typing import Optional, Dict

from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from routes.auth_routes import obter_usuario_autenticado
from services import musica_service

from core.temp_storage import (
    registrar_acesso,
    remover_arquivo_temporario,
    arquivo_em_uso,
)
from core.errors import ErroDeNegocio
from core.rate_limit import limitar_requisicoes
from core.paths import resolver_caminho_seguro
from services import midi_file_service, gaita_translation_service

router = APIRouter()
logger = logging.getLogger(__name__)

class ArquivoProtegidoResponse(FileResponse):
    async def __call__(self, scope, receive, send):
        with arquivo_em_uso(self.path):
            await super().__call__(scope, receive, send)

MENSAGEM_ERRO_INESPERADO = "Erro interno ao processar a solicitação."


@router.get("/midi/partes/{caminho_completo:path}")
async def get_partes(
    caminho_completo: str,
    request: Request,
    usuario: dict = Depends(obter_usuario_autenticado)
):
    limitar_requisicoes(request, "midi-partes", 30, 60)
    try:
        midi = musica_service.buscar_midi_por_path(caminho_completo)

        if not midi:
            raise HTTPException(
                status_code=404,
                detail="Arquivo MIDI não encontrado."
            )
        partes = midi_file_service.baixar_e_extrair_partes(caminho_completo)
        return {"partes": partes}
    except (ValueError, ErroDeNegocio) as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception:
        logger.exception("Erro inesperado em GET /midi/partes/%s", caminho_completo)
        raise HTTPException(status_code=500, detail=MENSAGEM_ERRO_INESPERADO)

@router.get("/midi/play/{caminho_completo:path}")

async def tocar_midi(
    caminho_completo: str,
    background_tasks: BackgroundTasks,
    request: Request,
    usuario: dict = Depends(obter_usuario_autenticado),
    partes: Optional[str] = ""
):
    limitar_requisicoes(request, "midi-play", 60, 60)
    try:
        midi = musica_service.buscar_midi_por_path(caminho_completo)

        if not midi:
            raise HTTPException(
                status_code=404,
                detail="Arquivo MIDI não encontrado."
            )
        lista_partes = partes.split(",") if partes else []

        if not lista_partes:
            caminho = resolver_caminho_seguro(caminho_completo)
            registrar_acesso(caminho)

            return ArquivoProtegidoResponse(
                caminho,
                media_type="audio/midi",
                filename=os.path.basename(caminho)
            )

        caminho_saida = midi_file_service.exportar_filtro_midi(
            caminho_completo,
            lista_partes
        )

        background_tasks.add_task(
            remover_arquivo_temporario,
            caminho_saida
        )

        return FileResponse(
            caminho_saida,
            media_type="audio/midi",
            filename=os.path.basename(caminho_saida)
        )

    except (ValueError, ErroDeNegocio) as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception:
        logger.exception(
            "Erro inesperado em GET /midi/play/%s",
            caminho_completo
        )
        raise HTTPException(
            status_code=500,
            detail=MENSAGEM_ERRO_INESPERADO
        )

class TraducaoRequest(BaseModel):
    musica_id: int = Field(gt=0)
    caminho_completo: str = Field(min_length=1, max_length=512)
    parte_id: str = Field(
        min_length=1,
        max_length=32,
        pattern=r"^(track|channel)_[0-9]+$"
    )
    tom_gaita: str = Field(min_length=1, max_length=10)
    tipo_gaita: str = Field(min_length=1, max_length=50)
    overrides: Optional[Dict[str, str]] = Field(default=None, max_length=100)

@router.post("/midi/traduzir")
async def traduzir_tablatura(
    req: TraducaoRequest,
    request: Request,
    usuario: dict = Depends(obter_usuario_autenticado)
):
    limitar_requisicoes(request, "midi-traduzir", 30, 60)
    try:
        midi = musica_service.buscar_midi_por_path(req.caminho_completo)

        if not midi or midi["musica_id"] != req.musica_id:
            raise HTTPException(
                status_code=404,
                detail="Arquivo MIDI não encontrado."
            )
        resultado = gaita_translation_service.processar_traducao_gaita(
            caminho_completo=req.caminho_completo,
            parte_id=req.parte_id,
            tom=req.tom_gaita,
            tipo=req.tipo_gaita,
            overrides=req.overrides or {}
        )

        return {
            "posicoes": resultado
        }

    except (ValueError, ErroDeNegocio) as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception:
        logger.exception("Erro inesperado em POST /midi/traduzir (parte_id=%s)", req.parte_id)
        raise HTTPException(status_code=500, detail=MENSAGEM_ERRO_INESPERADO)