
from core.supabase_client import supabase_admin


def buscar_tons_por_tipo(tipo: str = "") -> list:
    query = supabase_admin.table("layouts_gaita").select("tom")

    if tipo:
        query = query.eq("tipo", tipo)

    resposta = query.execute()
    return resposta.data or []


def buscar_layout_por_tom_tipo(tom: str, tipo: str) -> dict | None:
    resposta = (
        supabase_admin.table("layouts_gaita")
        .select("id")
        .eq("tipo", tipo)
        .eq("tom", tom)
        .limit(1)
        .execute()
    )

    if not resposta.data:
        return None

    return resposta.data[0]
