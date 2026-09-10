"""Regras do fluxo "esqueci a senha" — geração, validação e consumo de tokens.

O app não usa Supabase Auth: `usuarios` é uma tabela comum e a senha é um hash
SHA-256 (hex, sem salt) calculado no frontend. Este serviço apenas:

  - cria um token de uso único e com validade (tabela `password_resets`);
  - ao redefinir, grava o novo hash que o frontend enviou (mesmo esquema do
    cadastro — a política de senha continua validada só no cliente).

Todo acesso ao banco vai pela chave service_role (supabase_admin):
`password_resets` não tem policy de RLS, então é invisível para a chave
publishable usada pelo frontend.
"""

import hashlib
import re
import secrets
from datetime import datetime, timedelta, timezone

from core.errors import ErroDeNegocio
from core.supabase_client import supabase_admin

# Janela de validade do link.
VALIDADE_MINUTOS = 30
# Intervalo mínimo entre dois pedidos para o mesmo usuário (anti-flood).
INTERVALO_REENVIO_MINUTOS = 2
# O frontend manda a senha já como SHA-256 hex (64 chars) — ver hashPassword()
# em frontend/src/services/authService.js.
_RE_SHA256_HEX = re.compile(r"^[a-f0-9]{64}$")


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def _parse_ts(valor: str) -> datetime:
    # Supabase devolve ISO 8601 com offset ("+00:00") ou "Z".
    return datetime.fromisoformat(valor.replace("Z", "+00:00"))


def criar_solicitacao(email: str) -> str | None:
    """Se o e-mail existir e não houver pedido recente, cria o token e devolve
    ele em texto puro (para montar o link). Caso contrário devolve None — quem
    chama responde 200 de qualquer forma, sem revelar se o e-mail existe.
    """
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

    limite = (_agora() - timedelta(minutes=INTERVALO_REENVIO_MINUTOS)).isoformat()
    recentes = (
        supabase_admin.table("password_resets")
        .select("id")
        .eq("usuario_id", usuario["id"])
        .gt("created_at", limite)
        .limit(1)
        .execute()
    )
    if recentes.data:
        return None

    token = secrets.token_urlsafe(32)
    supabase_admin.table("password_resets").insert(
        {
            "usuario_id": usuario["id"],
            "token_hash": _hash_token(token),
            "expires_at": (_agora() + timedelta(minutes=VALIDADE_MINUTOS)).isoformat(),
        }
    ).execute()
    return token


def redefinir(token: str, senha_hash: str) -> None:
    """Valida o token e grava a nova senha (hash). Levanta ErroDeNegocio se o
    link for inválido / expirado / já usado, ou se o hash não tiver o formato
    esperado (SHA-256 hex).
    """
    if not token or not _RE_SHA256_HEX.match(senha_hash or ""):
        raise ErroDeNegocio("Link inválido ou expirado.")

    resp = (
        supabase_admin.table("password_resets")
        .select("id, usuario_id, expires_at, used")
        .eq("token_hash", _hash_token(token))
        .limit(1)
        .execute()
    )
    linha = resp.data[0] if resp.data else None
    if not linha or linha["used"] or _parse_ts(linha["expires_at"]) < _agora():
        raise ErroDeNegocio("Link inválido ou expirado.")

    supabase_admin.table("usuarios").update({"senha": senha_hash}).eq(
        "id", linha["usuario_id"]
    ).execute()

    # Consome este token e invalida quaisquer outros pendentes do mesmo usuário.
    supabase_admin.table("password_resets").update({"used": True}).eq(
        "usuario_id", linha["usuario_id"]
    ).eq("used", False).execute()
