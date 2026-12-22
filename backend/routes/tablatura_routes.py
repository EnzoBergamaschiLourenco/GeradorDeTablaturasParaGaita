
import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from core.errors import ErroDeNegocio
from routes.auth_routes import obter_usuario_autenticado
from services import tablatura_service


logger = logging.getLogger(__name__)

MENSAGEM_ERRO_INESPERADO = "Erro interno ao processar a solicitação."

router = APIRouter(prefix="/tablaturas", tags=["Tablaturas"])

class CriarTablaturaRequest(BaseModel):
    tablatura: str = Field(min_length=1, max_length=100_000)
    data: str = Field(min_length=1, max_length=40)
    midi_id: int | None = Field(default=None, gt=0)
    musica_id: int = Field(gt=0)
    gaita_id: int = Field(gt=0)


class AtualizarTablaturaRequest(BaseModel):
    tablatura: str = Field(min_length=1, max_length=100_000)


class AvaliarMidiRequest(BaseModel):
    nota: int = Field(ge=1, le=5)

@router.get("")
def listar_tablaturas(
    musica_ids: list[int] | None = Query(default=None),
    usuario_ids: list[int] | None = Query(default=None),
    tom: str = "",
    tipo: str = ""
):
    return {
        "tablaturas": tablatura_service.buscar_tablaturas(
            musica_ids, usuario_ids, tom, tipo
        )
    }


@router.get("/{tablatura_id}")
def obter_tablatura(tablatura_id: int):
    tablatura = tablatura_service.buscar_tablatura_por_id(tablatura_id)

    if not tablatura:
        raise HTTPException(status_code=404, detail="Tablatura não encontrada.")

    return {"tablatura": tablatura}


@router.get("/{tablatura_id}/curtidas/contagem")
def obter_contagem_curtidas(tablatura_id: int):
    return {"total": tablatura_service.contar_curtidas(tablatura_id)}


@router.get("/{tablatura_id}/curtidas/minha")
def verificar_minha_curtida(
    tablatura_id: int,
    usuario: dict = Depends(obter_usuario_autenticado)
):
    return {
        "curtiu": tablatura_service.usuario_curtiu(
            tablatura_id, usuario["id"]
        )
    }


@router.post("/{tablatura_id}/curtidas")
def curtir_tablatura(
    tablatura_id: int,
    usuario: dict = Depends(obter_usuario_autenticado)
):
    sucesso = tablatura_service.adicionar_curtida(tablatura_id, usuario["id"])
    if not sucesso:
        raise HTTPException(status_code=404, detail="Tablatura não encontrada.")
    return {"sucesso": True}


@router.delete("/{tablatura_id}/curtidas")
def descurtir_tablatura(
    tablatura_id: int,
    usuario: dict = Depends(obter_usuario_autenticado)
):
    sucesso = tablatura_service.remover_curtida(tablatura_id, usuario["id"])
    if not sucesso:
        raise HTTPException(status_code=404, detail="Tablatura não encontrada.")
    return {"sucesso": True}


@router.put("/{tablatura_id}")
def atualizar_tablatura(
    tablatura_id: int,
    req: AtualizarTablaturaRequest,
    usuario: dict = Depends(obter_usuario_autenticado)
):
    atualizada = tablatura_service.atualizar_texto_tablatura(
        tablatura_id, usuario["id"], req.tablatura
    )

    if not atualizada:
        raise HTTPException(
            status_code=404,
            detail="Tablatura não encontrada ou você não tem permissão para editá-la."
        )

    return {"sucesso": True}


@router.delete("/{tablatura_id}")
def excluir_tablatura(
    tablatura_id: int,
    usuario: dict = Depends(obter_usuario_autenticado)
):
    excluida = tablatura_service.excluir_tablatura(
        tablatura_id, usuario["id"]
    )

    if not excluida:
        raise HTTPException(
            status_code=404,
            detail="Tablatura não encontrada ou você não tem permissão para excluí-la."
        )

    return {"sucesso": True}


@router.post("")
def criar_tablatura(
    req: CriarTablaturaRequest,
    usuario: dict = Depends(obter_usuario_autenticado)
):
    try:
        tablatura = tablatura_service.salvar_nova_tablatura(
            tablatura=req.tablatura,
            data=req.data,
            usuario_id=usuario["id"],
            midi_id=req.midi_id,
            musica_id=req.musica_id,
            gaita_id=req.gaita_id
        )

        return {"tablatura": tablatura}

    except (ValueError, ErroDeNegocio) as erro:
        raise HTTPException(
            status_code=400,
            detail=str(erro)
        )

    except Exception:
        logger.exception("Erro inesperado em POST /tablaturas")

        raise HTTPException(
            status_code=500,
            detail=MENSAGEM_ERRO_INESPERADO
        )


@router.get("/avaliacoes-midi/{midi_id}/minha")
def buscar_minha_avaliacao_midi(
    midi_id: int,
    usuario: dict = Depends(obter_usuario_autenticado),
):
    if midi_id <= 0:
        raise HTTPException(status_code=404, detail="Arquivo MIDI não encontrado.")

    avaliacao = tablatura_service.buscar_avaliacao_midi(usuario["id"], midi_id)
    return {"avaliacao": avaliacao}


@router.post("/avaliacoes-midi/{midi_id}")
def avaliar_midi(
    midi_id: int,
    req: AvaliarMidiRequest,
    usuario: dict = Depends(obter_usuario_autenticado)
):
    if req.nota < 1 or req.nota > 5:
        raise HTTPException(
            status_code=400,
            detail="A nota deve estar entre 1 e 5."
        )

    if midi_id <= 0:
        raise HTTPException(status_code=404, detail="Arquivo MIDI não encontrado.")

    resultado = tablatura_service.avaliar_midi(
        usuario_id=usuario["id"],
        midi_id=midi_id,
        nota=req.nota
    )

    if resultado.data is not True:
        raise HTTPException(status_code=404, detail="Arquivo MIDI não encontrado.")

    return {"sucesso": True}
