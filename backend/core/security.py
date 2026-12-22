
import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
load_dotenv()

from argon2 import PasswordHasher
from argon2.exceptions import (
    InvalidHashError,
    VerificationError,
    VerifyMismatchError,
)
from jose import JWTError, jwt


# ============================================================
# CONFIGURAÇÕES
# ============================================================

JWT_ALGORITHM = "HS256"
JWT_ACCESS_TOKEN_MINUTES = int(
    os.getenv("JWT_ACCESS_TOKEN_MINUTES", "60")
)

password_hasher = PasswordHasher()


def _get_jwt_secret() -> str:
    """
    Recupera a chave privada utilizada para assinar os JWTs.
    A aplicação não deve utilizar uma chave padrão ou previsível.
    """
    secret = os.getenv("JWT_SECRET_KEY")

    if not secret or len(secret) < 32:
        raise RuntimeError(
            "JWT_SECRET_KEY não configurada ou muito curta. "
            "Configure uma chave aleatória com pelo menos 32 caracteres."
        )

    return secret


# ============================================================
# SENHAS
# ============================================================

def hash_password(password: str) -> str:
    """
    Gera um hash Argon2id para armazenamento seguro da senha.
    """
    if not password:
        raise ValueError("A senha não pode ser vazia.")

    return password_hasher.hash(password)


def verify_password(
    password: str,
    stored_hash: str,
) -> tuple[bool, bool]:
    """
    Verifica uma senha armazenada.

    Retorna:
        (senha_valida, precisa_migrar)

    Argon2id:
        (True, False) quando válida.
        (False, False) quando inválida.

    SHA-256 antigo:
        (True, True) quando válida.
        (False, False) quando inválida.
    """

    if not password or not stored_hash:
        return False, False

    # Hashes Argon2id começam com este identificador.
    if stored_hash.startswith("$argon2id$"):
        try:
            return password_hasher.verify(
                stored_hash,
                password,
            ), False

        except (
            VerifyMismatchError,
            VerificationError,
            InvalidHashError,
        ):
            return False, False

    # Compatibilidade com as senhas antigas:
    # SHA-256 hexadecimal, sem salt.
    hash_antigo = hashlib.sha256(
        password.encode("utf-8")
    ).hexdigest()

    if hmac.compare_digest(hash_antigo, stored_hash):
        return True, True

    return False, False


# ============================================================
# JWT
# ============================================================

def create_access_token(user_id: int, token_version: int = 0) -> str:
    """
    Gera um JWT de acesso associado ao ID do usuário.
    """

    if user_id <= 0 or token_version < 0:
        raise ValueError("Identificador ou versão de sessão inválidos.")

    agora = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "type": "access",
        "ver": token_version,
        "iat": agora,
        "exp": agora + timedelta(
            minutes=JWT_ACCESS_TOKEN_MINUTES
        ),
    }

    return jwt.encode(
        payload,
        _get_jwt_secret(),
        algorithm=JWT_ALGORITHM,
    )


def decode_access_token(token: str) -> int:
    """Valida um JWT e retorna o ID do usuário."""
    user_id, _ = decode_access_token_versioned(token)
    return user_id


def decode_access_token_versioned(token: str) -> tuple[int, int]:
    """Valida um JWT e retorna o ID e a versão de sessão."""
    try:
        payload = jwt.decode(
            token,
            _get_jwt_secret(),
            algorithms=[JWT_ALGORITHM],
        )

        if payload.get("type") != "access":
            raise ValueError("Tipo de token inválido.")

        subject = payload.get("sub")
        if not subject:
            raise ValueError("Token sem identificação de usuário.")

        user_id = int(subject)
        token_version = payload.get("ver", 0)

        if user_id <= 0:
            raise ValueError("Identificador de usuário inválido.")

        if (
            isinstance(token_version, bool)
            or not isinstance(token_version, int)
            or token_version < 0
        ):
            raise ValueError("Versão de sessão inválida.")

        return user_id, token_version

    except (JWTError, TypeError, ValueError) as exc:
        raise ValueError("Token inválido ou expirado.") from exc
