
import os
import uuid

from core.supabase_client import supabase_admin
from core.midi_validation import MAX_MIDI_SIZE_BYTES, validar_conteudo_midi


def buscar_musicas_por_ids(ids: list[int]) -> list:
    if not ids:
        return []

    resposta = (
        supabase_admin.table("musicas")
        .select("id, nome, autor, letra")
        .in_("id", ids)
        .execute()
    )
    return resposta.data or []


def buscar_musica_exata(nome: str, autor: str) -> dict | None:
    resposta = (
        supabase_admin.table("musicas")
        .select("id, letra")
        .eq("nome", nome)
        .eq("autor", autor)
        .limit(1)
        .execute()
    )

    if not resposta.data:
        return None

    return resposta.data[0]


def criar_musica(nome: str, autor: str, letra: str) -> dict:
    nome = nome.strip()
    autor = autor.strip()
    letra = letra.strip()

    if not nome or not autor or not letra:
        raise ValueError("Nome, autor e letra são obrigatórios.")

    resposta = (
        supabase_admin.table("musicas")
        .insert({"nome": nome, "autor": autor, "letra": letra})
        .execute()
    )

    if not resposta.data:
        raise RuntimeError("Não foi possível cadastrar a música.")

    return resposta.data[0]


def buscar_arquivos_midi_por_musica(musica_id: int) -> list:
    resposta = (
        supabase_admin.table("arquivos_midi")
        .select("id, arquivo_midi, path")
        .eq("musica_id", musica_id)
        .execute()
    )
    return resposta.data or []


def buscar_avaliacoes_midi(midi_ids: list[int]) -> list:
    if not midi_ids:
        return []

    resposta = (
        supabase_admin.table("avaliacoes_midi")
        .select("midi_id, nota")
        .in_("midi_id", midi_ids)
        .execute()
    )
    return resposta.data or []


def upload_arquivo_midi(musica_id: int, arquivo) -> dict:
    musica = (
        supabase_admin.table("musicas")
        .select("id")
        .eq("id", musica_id)
        .limit(1)
        .execute()
    )
    if not musica.data:
        raise ValueError("A música selecionada não existe. Selecione a música novamente.")

    nome_original = os.path.basename(arquivo.filename or "arquivo.mid")

    extensao = os.path.splitext(nome_original)[1].lower()
    if extensao not in (".mid", ".midi"):
        raise ValueError("Envie um arquivo MIDI válido (.mid ou .midi).")

    arquivo.file.seek(0)
    conteudo = arquivo.file.read(MAX_MIDI_SIZE_BYTES + 1)
    if not conteudo:
        raise ValueError("O arquivo enviado está vazio.")

    validar_conteudo_midi(conteudo)

    nome_seguro = (
        nome_original
        .replace("/", "_")
        .replace("\\", "_")
    )

    caminho = f"{musica_id}/{uuid.uuid4().hex}_{nome_seguro}"
    content_type = "audio/midi"

    storage = supabase_admin.storage.from_("Arquivos MIDI")
    try:
        storage.upload(
            caminho,
            conteudo,
            file_options={
                "content-type": content_type,
                "upsert": "false",
            },
        )

        resposta = (
            supabase_admin.table("arquivos_midi")
            .insert({
                "arquivo_midi": nome_original,
                "musica_id": musica_id,
                "path": caminho,
            })
            .execute()
        )

        if not resposta.data:
            raise RuntimeError("Não foi possível registrar o arquivo MIDI.")

        return resposta.data[0]

    except Exception:
        # Evita deixar um arquivo órfão no Storage se o envio ou registro falhar.
        try:
            storage.remove([caminho])
        except Exception:
            import logging
            logging.getLogger(__name__).exception(
                "Falha ao limpar objeto MIDI após erro no upload: %s",
                caminho,
            )
        raise

def buscar_midi_por_path(caminho: str) -> dict | None:
    resposta = (
        supabase_admin.table("arquivos_midi")
        .select("id, musica_id, path")
        .eq("path", caminho)
        .limit(1)
        .execute()
    )

    return resposta.data[0] if resposta.data else None