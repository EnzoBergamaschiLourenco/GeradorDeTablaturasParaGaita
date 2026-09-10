import logging
import os

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel

from core.errors import ErroDeNegocio
from services import email_service, password_reset_service

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)

MENSAGEM_ERRO_INESPERADO = "Erro interno ao processar a solicitação."


class EsqueciSenhaRequest(BaseModel):
    email: str


class RedefinirSenhaRequest(BaseModel):
    token: str
    senha_hash: str  # SHA-256 hex, calculado no frontend (hashPassword)


def _enviar_email_seguro(destino: str, link: str) -> None:
    """Alvo do BackgroundTask: uma falha de SMTP não pode derrubar nada nem
    vazar para o cliente (que já recebeu 200). Fica só no log do servidor."""
    try:
        email_service.enviar_email_redefinicao(destino, link)
    except Exception:
        logger.exception("Falha ao enviar e-mail de redefinição para %s", destino)


@router.post("/esqueci-senha")
async def esqueci_senha(req: EsqueciSenhaRequest, background: BackgroundTasks):
    email = req.email.strip().lower()
    try:
        token = password_reset_service.criar_solicitacao(email)
    except Exception:
        logger.exception("Erro inesperado em POST /auth/esqueci-senha")
        raise HTTPException(status_code=500, detail=MENSAGEM_ERRO_INESPERADO)

    if token:
        base = os.getenv("FRONTEND_BASE_URL", "http://localhost:5173")
        link = f"{base}/RedefinirSenha?token={token}"
        background.add_task(_enviar_email_seguro, email, link)

    # Sempre 200: a resposta não revela se o e-mail está cadastrado.
    return {"ok": True}


@router.post("/redefinir-senha")
async def redefinir_senha(req: RedefinirSenhaRequest):
    try:
        password_reset_service.redefinir(req.token, req.senha_hash)
    except ErroDeNegocio as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        logger.exception("Erro inesperado em POST /auth/redefinir-senha")
        raise HTTPException(status_code=500, detail=MENSAGEM_ERRO_INESPERADO)

    return {"ok": True}
