
import re
import uuid
import warnings
from io import BytesIO

from PIL import Image, UnidentifiedImageError

from core.security import hash_password, verify_password
from core.supabase_client import supabase_admin


TAMANHO_MAXIMO_AVATAR = 5 * 1024 * 1024
NOME_MAXIMO = 100
EMAIL_MAXIMO = 254
SENHA_MINIMA = 8
SENHA_MAXIMA = 128
DIMENSAO_MAXIMA_AVATAR = 4096
PIXELS_MAXIMOS_AVATAR = 16_000_000

FORMATOS_AVATAR = {
    "JPEG": ("jpg", "image/jpeg"),
    "PNG": ("png", "image/png"),
    "WEBP": ("webp", "image/webp"),
    "GIF": ("gif", "image/gif"),
}

REGEX_EMAIL = re.compile(
    r"^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
    r"(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)+$"
)


def _validar_nome(nome: str) -> str:
    if not isinstance(nome, str):
        raise ValueError("Nome inválido.")

    nome = nome.strip()

    if not nome:
        raise ValueError("O nome não pode ser vazio.")

    if len(nome) > NOME_MAXIMO:
        raise ValueError(f"O nome deve ter no máximo {NOME_MAXIMO} caracteres.")

    return nome


def _normalizar_email(email: str) -> str:
    if not isinstance(email, str):
        raise ValueError("E-mail inválido.")

    email = email.strip().lower()

    if not email or len(email) > EMAIL_MAXIMO or not REGEX_EMAIL.fullmatch(email):
        raise ValueError("Informe um endereço de e-mail válido.")

    return email


def _validar_senha(senha: str, exigir_minimo: bool = True) -> str:
    if not isinstance(senha, str):
        raise ValueError("Senha inválida.")

    if exigir_minimo and len(senha) < SENHA_MINIMA:
        raise ValueError(
            f"A senha deve ter pelo menos {SENHA_MINIMA} caracteres."
        )

    if len(senha) > SENHA_MAXIMA:
        raise ValueError(
            f"A senha deve ter no máximo {SENHA_MAXIMA} caracteres."
        )

    if exigir_minimo and not senha:
        raise ValueError("A senha não pode ser vazia.")

    return senha


def _usuario_publico(usuario: dict) -> dict:
    """Remove informações privadas antes de devolver os dados do usuário."""
    return {
        "id": usuario["id"],
        "nome": usuario["nome"],
        "email": usuario["email"],
        "foto_perfil": usuario.get("foto_perfil") or "",
    }


def buscar_usuario_por_email(email: str) -> dict | None:
    """Busca um usuário pelo e-mail, sem expor sua senha."""
    email = _normalizar_email(email)

    resposta = (
        supabase_admin.table("usuarios")
        .select("id, nome, email, senha, foto_perfil, token_version")
        .eq("email", email)
        .limit(1)
        .execute()
    )

    if not resposta.data:
        return None

    return resposta.data[0]


def buscar_usuario_por_id(usuario_id: int) -> dict | None:
    """Busca um usuário pelo identificador interno."""
    resposta = (
        supabase_admin.table("usuarios")
        .select("id, nome, email, foto_perfil, token_version")
        .eq("id", usuario_id)
        .limit(1)
        .execute()
    )

    if not resposta.data:
        return None

    return resposta.data[0]


def buscar_versao_token(usuario_id: int) -> int:
    resposta = (
        supabase_admin.table("usuarios")
        .select("token_version")
        .eq("id", usuario_id)
        .limit(1)
        .execute()
    )

    if not resposta.data:
        raise ValueError("Usuário não encontrado.")

    return int(resposta.data[0].get("token_version", 0))


def autenticar_usuario(email: str, senha: str) -> dict | None:
    """
    Valida as credenciais.

    Se a senha estiver no formato antigo SHA-256, converte automaticamente
    para Argon2id após uma autenticação bem-sucedida.
    """
    email = _normalizar_email(email)
    senha = _validar_senha(senha, exigir_minimo=False)

    usuario = buscar_usuario_por_email(email)

    if not usuario:
        return None

    senha_valida, precisa_atualizar = verify_password(
        senha,
        usuario["senha"],
    )

    if not senha_valida:
        return None

    if precisa_atualizar:
        novo_hash = hash_password(senha)

        (
            supabase_admin.table("usuarios")
            .update({"senha": novo_hash})
            .eq("id", usuario["id"])
            .execute()
        )

    usuario_publico = _usuario_publico(usuario)
    usuario_publico["token_version"] = int(usuario.get("token_version", 0))
    return usuario_publico


def registrar_usuario(
    nome: str,
    email: str,
    senha: str,
    foto_perfil: str = "",
) -> dict:
    """Cria um usuário armazenando sua senha com Argon2id."""
    nome = _validar_nome(nome)
    email = _normalizar_email(email)
    senha = _validar_senha(senha)

    # A foto de perfil só pode ser definida pelo endpoint autenticado de avatar.
    novo_usuario = {
        "nome": nome,
        "email": email,
        "senha": hash_password(senha),
        "foto_perfil": "",
    }

    resposta = (
        supabase_admin.table("usuarios")
        .insert(novo_usuario)
        .execute()
    )

    if not resposta.data:
        raise RuntimeError("Não foi possível cadastrar o usuário.")

    return _usuario_publico(resposta.data[0])


def atualizar_perfil(
    usuario_id: int,
    nome: str,
    foto_perfil: str = "",
) -> dict:
    """Atualiza o nome do usuário autenticado sem aceitar URLs de avatar."""
    nome = _validar_nome(nome)

    # A foto é alterada exclusivamente pelo endpoint autenticado de avatar.
    resposta = (
        supabase_admin.table("usuarios")
        .update({"nome": nome})
        .eq("id", usuario_id)
        .execute()
    )

    if not resposta.data:
        raise RuntimeError("Não foi possível atualizar o perfil.")

    return _usuario_publico(resposta.data[0])


def alterar_senha(usuario_id: int, senha_atual: str, senha_nova: str) -> None:
    """Altera a senha após verificar a senha atual."""
    senha_atual = _validar_senha(senha_atual, exigir_minimo=False)
    senha_nova = _validar_senha(senha_nova)

    resposta = (
        supabase_admin.table("usuarios")
        .select("senha")
        .eq("id", usuario_id)
        .limit(1)
        .execute()
    )

    if not resposta.data:
        raise ValueError("Usuário não encontrado.")

    senha_hash_atual = resposta.data[0]["senha"]
    senha_valida, _ = verify_password(senha_atual, senha_hash_atual)

    if not senha_valida:
        raise ValueError("A senha atual está incorreta.")

    novo_hash = hash_password(senha_nova)

    resposta = supabase_admin.rpc(
        "alterar_senha_com_sessao_verificada",
        {
            "p_usuario_id": usuario_id,
            "p_senha_hash_atual": senha_hash_atual,
            "p_senha_hash_novo": novo_hash,
        },
    ).execute()

    if resposta.data is not True:
        raise ValueError(
            "A senha foi alterada em outra operação. Faça login novamente."
        )


def excluir_usuario(usuario_id: int, senha: str) -> None:
    """Exclui a conta após verificar a senha atual."""
    senha = _validar_senha(senha, exigir_minimo=False)

    resposta = (
        supabase_admin.table("usuarios")
        .select("senha")
        .eq("id", usuario_id)
        .limit(1)
        .execute()
    )

    if not resposta.data:
        raise ValueError("Usuário não encontrado.")

    senha_hash_atual = resposta.data[0]["senha"]
    senha_valida, _ = verify_password(senha, senha_hash_atual)

    if not senha_valida:
        raise ValueError("A senha está incorreta.")

    resposta = supabase_admin.rpc(
        "excluir_usuario_com_dados_verificada",
        {
            "p_usuario_id": usuario_id,
            "p_senha_hash_atual": senha_hash_atual,
        },
    ).execute()

    if resposta.data is not True:
        raise RuntimeError("Não foi possível excluir a conta.")

    # Remove também os arquivos públicos do avatar, quando existentes.
    try:
        storage = supabase_admin.storage.from_("Fotos de perfil")
        itens = storage.list(f"usuarios/{usuario_id}")
        caminhos = [
            f"usuarios/{usuario_id}/{item['name']}"
            for item in (itens or [])
            if item.get("name")
        ]
        if caminhos:
            storage.remove(caminhos)
    except Exception:
        import logging
        logging.getLogger(__name__).exception(
            "Conta %s excluída, mas houve falha ao remover arquivos do avatar.",
            usuario_id,
        )


def upload_avatar(usuario_id: int, arquivo, content_type: str = "") -> str:
    """Valida e envia o avatar ao Supabase Storage."""
    # Lê no máximo 5 MB + 1 byte, evitando carregar arquivos enormes na memória.
    conteudo = arquivo.file.read(TAMANHO_MAXIMO_AVATAR + 1)

    if not conteudo:
        raise ValueError("O arquivo enviado está vazio.")

    if len(conteudo) > TAMANHO_MAXIMO_AVATAR:
        raise ValueError("A imagem deve ter no máximo 5 MB.")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)

            imagem = Image.open(BytesIO(conteudo))

            formato = imagem.format

            if formato not in FORMATOS_AVATAR:
                raise ValueError("Formato de imagem não permitido.")

            largura, altura = imagem.size

            if (
                largura <= 0
                or altura <= 0
                or largura > DIMENSAO_MAXIMA_AVATAR
                or altura > DIMENSAO_MAXIMA_AVATAR
                or largura * altura > PIXELS_MAXIMOS_AVATAR
            ):
                raise ValueError("As dimensões da imagem não são permitidas.")

            # Verifica a integridade real do arquivo, não apenas sua extensão.
            imagem.verify()

    except ValueError:
        raise
    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ):
        raise ValueError("O arquivo enviado não é uma imagem válida.")

    extensao, mime_real = FORMATOS_AVATAR[formato]

    caminho = f"usuarios/{usuario_id}/{uuid.uuid4().hex}.{extensao}"

    storage = supabase_admin.storage.from_("Fotos de perfil")
    storage.upload(
        caminho,
        conteudo,
        file_options={
            "content-type": mime_real,
            "upsert": "false",
        },
    )

    foto_perfil = storage.get_public_url(caminho)

    try:
        resposta = (
            supabase_admin.table("usuarios")
            .update({"foto_perfil": foto_perfil})
            .eq("id", usuario_id)
            .execute()
        )

        if not resposta.data:
            raise RuntimeError("Não foi possível atualizar a foto do perfil.")

    except Exception:
        # Não deixa o objeto recém-enviado órfão caso a atualização do usuário falhe.
        try:
            storage.remove([caminho])
        except Exception:
            import logging
            logging.getLogger(__name__).exception(
                "Falha ao remover avatar não associado: %s",
                caminho,
            )
        raise

    return foto_perfil
