
"""Regras do fluxo de recuperação de senha."""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from core.errors import ErroDeNegocio
from core.security import hash_password
from core.supabase_client import supabase_admin


VALIDADE_MINUTOS = 30
INTERVALO_REENVIO_MINUTOS = 2

SENHA_MINIMA = 8
SENHA_MAXIMA = 128
TOKEN_MAXIMO = 512


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def _validar_senha(senha: str) -> None:
    if not isinstance(senha, str) or len(senha) < SENHA_MINIMA:
        raise ErroDeNegocio(
            f"A senha deve ter pelo menos {SENHA_MINIMA} caracteres."
        )

    if len(senha) > SENHA_MAXIMA:
        raise ErroDeNegocio(
            f"A senha deve ter no máximo {SENHA_MAXIMA} caracteres."
        )


def criar_solicitacao(email: str) -> str | None:
    """Cria um token de recuperação respeitando o intervalo mínimo
    mesmo quando existem solicitações simultâneas.
    """
    email = email.strip().lower()

    resp = (
        supabase_admin.table("usuarios")
        .select("id, email")
        .eq("email", email)
        .limit(1)
        .execute()
    )

    if not resp.data:
        return None

    usuario = resp.data[0]
    token = secrets.token_urlsafe(32)

    resposta = supabase_admin.rpc(
        "criar_solicitacao_recuperacao",
        {
            "p_usuario_id": usuario["id"],
            "p_token_hash": _hash_token(token),
            "p_expires_at": (
                _agora() + timedelta(minutes=VALIDADE_MINUTOS)
            ).isoformat(),
        },
    ).execute()

    if resposta.data is not True:
        return None

    return token

def redefinir(token: str, senha: str) -> None:
    """Redefine a senha e consome o token atomicamente no PostgreSQL."""
    if (
        not isinstance(token, str)
        or not token
        or len(token) > TOKEN_MAXIMO
    ):
        raise ErroDeNegocio("Link inválido ou expirado.")

    _validar_senha(senha)

    senha_hash = hash_password(senha)

    resposta = supabase_admin.rpc(
        "redefinir_senha_com_token",
        {
            "p_token_hash": _hash_token(token),
            "p_senha_hash": senha_hash,
        },
    ).execute()

    if resposta.data is not True:
        raise ErroDeNegocio("Link inválido ou expirado.")
