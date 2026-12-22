
import logging

from core.errors import ErroDeNegocio
from core.supabase_client import supabase_admin


logger = logging.getLogger(__name__)


SELECT_TבלATURAS = """
    id,
    tablatura,
    data,
    usuario_id,
    musica_id,
    midi_id,
    gaita_id,
    musicas ( id, nome, autor ),
    usuarios ( id, nome ),
    layouts_gaita ( id, tom, tipo ),
    arquivos_midi ( id, arquivo_midi ),
    curtidas ( id, bool_curtida )
"""


def buscar_tablaturas(
    musica_ids: list[int] | None = None,
    usuario_ids: list[int] | None = None,
    tom: str = "",
    tipo: str = ""
) -> list:
    if musica_ids == [] or usuario_ids == []:
        return []

    query = supabase_admin.table("tablaturas").select(SELECT_TבלATURAS)

    if musica_ids is not None:
        query = query.in_("musica_id", musica_ids)

    if usuario_ids is not None:
        query = query.in_("usuario_id", usuario_ids)

    if tom or tipo:
        # O relacionamento precisa ser interno para filtrar os resultados.
        query = supabase_admin.table("tablaturas").select(
            SELECT_TבלATURAS.replace(
                "layouts_gaita (",
                "layouts_gaita!inner ("
            )
        )

        if musica_ids is not None:
            query = query.in_("musica_id", musica_ids)

        if usuario_ids is not None:
            query = query.in_("usuario_id", usuario_ids)

    if tom:
        query = query.eq("layouts_gaita.tom", tom)

    if tipo:
        query = query.eq("layouts_gaita.tipo", tipo)

    resposta = query.execute()
    return resposta.data or []


def buscar_tablatura_por_id(tablatura_id: int) -> dict | None:
    resposta = (
        supabase_admin.table("tablaturas")
        .select(SELECT_TבלATURAS.replace(",\n    curtidas ( id, bool_curtida )", ""))
        .eq("id", tablatura_id)
        .limit(1)
        .execute()
    )

    return resposta.data[0] if resposta.data else None


def contar_curtidas(tablatura_id: int) -> int:
    resposta = (
        supabase_admin.table("curtidas")
        .select("id", count="exact", head=True)
        .eq("tablatura_id", tablatura_id)
        .eq("bool_curtida", True)
        .execute()
    )

    return resposta.count or 0


def usuario_curtiu(tablatura_id: int, usuario_id: int) -> bool:
    resposta = (
        supabase_admin.table("curtidas")
        .select("id")
        .eq("tablatura_id", tablatura_id)
        .eq("usuario_id", usuario_id)
        .eq("bool_curtida", True)
        .limit(1)
        .execute()
    )

    return bool(resposta.data)


def remover_curtida(tablatura_id: int, usuario_id: int) -> bool:
    resposta = supabase_admin.rpc(
        "remover_curtida_segura",
        {
            "p_tablatura_id": tablatura_id,
            "p_usuario_id": usuario_id,
        },
    ).execute()

    return resposta.data is True


def adicionar_curtida(tablatura_id: int, usuario_id: int) -> bool:
    resposta = supabase_admin.rpc(
        "adicionar_curtida_segura",
        {
            "p_tablatura_id": tablatura_id,
            "p_usuario_id": usuario_id,
        },
    ).execute()

    return resposta.data is True

def atualizar_texto_tablatura(
    tablatura_id: int,
    usuario_id: int,
    texto: str
) -> bool:
    resposta = (
        supabase_admin.table("tablaturas")
        .update({"tablatura": texto})
        .eq("id", tablatura_id)
        .eq("usuario_id", usuario_id)
        .execute()
    )

    return bool(resposta.data)


def excluir_tablatura(tablatura_id: int, usuario_id: int) -> bool:
    # Confere a propriedade usando o cliente administrativo no backend.
    # A função SQL chamada abaixo só é executável por service_role e realiza
    # a exclusão das curtidas + tablatura na mesma transação.
    registro = (
        supabase_admin.table("tablaturas")
        .select("id, usuario_id")
        .eq("id", tablatura_id)
        .limit(1)
        .execute()
    )

    if not registro.data:
        return False

    try:
        proprietario_id = int(registro.data[0]["usuario_id"])
        usuario_autenticado_id = int(usuario_id)
    except (KeyError, TypeError, ValueError):
        logger.exception(
            "Não foi possível validar a propriedade da tablatura %s.",
            tablatura_id,
        )
        return False

    if proprietario_id != usuario_autenticado_id:
        logger.warning(
            "Usuário %s tentou excluir tablatura %s pertencente a outro usuário.",
            usuario_autenticado_id,
            tablatura_id,
        )
        return False

    resposta = supabase_admin.rpc(
        "excluir_tablatura_segura",
        {"p_tablatura_id": tablatura_id},
    ).execute()

    return resposta.data is True


def salvar_nova_tablatura(
    tablatura: str,
    data: str,
    usuario_id: int,
    midi_id: int | None,
    musica_id: int,
    gaita_id: int
) -> dict:
    if midi_id is not None:
        midi = (
            supabase_admin.table("arquivos_midi")
            .select("id, musica_id")
            .eq("id", midi_id)
            .limit(1)
            .execute()
        )

        if not midi.data or midi.data[0]["musica_id"] != musica_id:
            raise ErroDeNegocio(
                "O arquivo MIDI selecionado não pertence à música informada."
            )

    resposta = (
        supabase_admin.table("tablaturas")
        .insert({
            "tablatura": tablatura,
            "data": data,
            "usuario_id": usuario_id,
            "midi_id": midi_id,
            "musica_id": musica_id,
            "gaita_id": gaita_id
        })
        .execute()
    )

    if not resposta.data:
        raise RuntimeError("Não foi possível salvar a tablatura.")

    return resposta.data[0]

def buscar_avaliacao_midi(usuario_id: int, midi_id: int) -> dict | None:
    resposta = (
        supabase_admin.table("avaliacoes_midi")
        .select("midi_id, nota, created_at")
        .eq("usuario_id", usuario_id)
        .eq("midi_id", midi_id)
        .limit(1)
        .execute()
    )

    return resposta.data[0] if resposta.data else None


def avaliar_midi(usuario_id, midi_id, nota):
    return supabase_admin.rpc(
        "registrar_avaliacao_midi_segura",
        {
            "p_usuario_id": usuario_id,
            "p_midi_id": midi_id,
            "p_nota": nota,
        },
    ).execute()