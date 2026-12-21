
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from routes.auth_routes import obter_usuario_autenticado
from services import tablatura_service


router = APIRouter(prefix="/tablaturas", tags=["Tablaturas"])


class CriarTablaturaRequest(BaseModel):
    tablatura: str
    data: str
    midi_id: int | None = None
    musica_id: int
    gaita_id: int


class AtualizarTablaturaRequest(BaseModel):
    tablatura: str


class AvaliarMidiRequest(BaseModel):
    nota: int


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
    tablatura_service.adicionar_curtida(tablatura_id, usuario["id"])
    return {"sucesso": True}


@router.delete("/{tablatura_id}/curtidas")
def descurtir_tablatura(
    tablatura_id: int,
    usuario: dict = Depends(obter_usuario_autenticado)
):
    tablatura_service.remover_curtida(tablatura_id, usuario["id"])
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

    except Exception as erro:
        raise HTTPException(status_code=400, detail=str(erro))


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

    tablatura_service.avaliar_midi(
        usuario_id=usuario["id"],
        midi_id=midi_id,
        nota=req.nota
    )

    return {"sucesso": True}
