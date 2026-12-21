
from core.supabase_client import supabase_admin


def listar_musicas() -> list:
    resposta = (
        supabase_admin.table("musicas")
        .select("id, nome, autor")
        .execute()
    )
    return resposta.data or []


def listar_usuarios() -> list:
    resposta = (
        supabase_admin.table("usuarios")
        .select("id, nome")
        .execute()
    )
    return resposta.data or []
