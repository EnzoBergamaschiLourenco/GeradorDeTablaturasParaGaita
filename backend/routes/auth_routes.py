import logging
import os

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Request,
)
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from fastapi import File, UploadFile
from starlette.concurrency import run_in_threadpool

from core.security import create_access_token, decode_access_token_versioned
from core.rate_limit import limitar_requisicoes
from services import auth_service

from core.errors import ErroDeNegocio
from services import email_service, password_reset_service

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)

MENSAGEM_ERRO_INESPERADO = "Erro interno ao processar a solicitação."


bearer_scheme = HTTPBearer(auto_error=False)


class RegistrarRequest(BaseModel):
    nome: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=254)
    senha: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    senha: str = Field(min_length=1, max_length=128)


def obter_usuario_autenticado(
    credenciais: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    """Valida o JWT e recupera o usuário correspondente."""
    if not credenciais:
        raise HTTPException(
            status_code=401,
            detail="Autenticação necessária.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        usuario_id, token_version = decode_access_token_versioned(credenciais.credentials)
    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Token inválido ou expirado.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    usuario = auth_service.buscar_usuario_por_id(usuario_id)

    if not usuario:
        raise HTTPException(
            status_code=401,
            detail="Usuário não encontrado.",
        )

    versao_atual = int(usuario.pop("token_version", 0))
    if versao_atual != token_version:
        raise HTTPException(
            status_code=401,
            detail="Sessão revogada. Faça login novamente.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return usuario

class EsqueciSenhaRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)


class RedefinirSenhaRequest(BaseModel):
    token: str = Field(min_length=1, max_length=512)
    senha: str = Field(min_length=8, max_length=128)


def _enviar_email_seguro(destino: str, link: str) -> None:
    """Alvo do BackgroundTask: uma falha de SMTP não pode derrubar nada nem
    vazar para o cliente (que já recebeu 200). Fica só no log do servidor."""
    try:
        email_service.enviar_email_redefinicao(destino, link)
    except Exception:
        logger.exception("Falha ao enviar e-mail de redefinição para %s", destino)


@router.post("/esqueci-senha")
def esqueci_senha(
    req: EsqueciSenhaRequest,
    background: BackgroundTasks,
    request: Request,
):
    limitar_requisicoes(request, "esqueci-senha", 3, 15 * 60)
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
def redefinir_senha(req: RedefinirSenhaRequest, request: Request):
    limitar_requisicoes(request, "redefinir-senha", 10, 15 * 60)
    try:
        password_reset_service.redefinir(req.token, req.senha)
    except ErroDeNegocio as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        logger.exception("Erro inesperado em POST /auth/redefinir-senha")
        raise HTTPException(status_code=500, detail=MENSAGEM_ERRO_INESPERADO)

    return {"ok": True}


@router.post("/registrar")
def registrar(req: RegistrarRequest, request: Request):
    limitar_requisicoes(request, "registrar", 5, 60 * 60)
    try:
        usuario = auth_service.registrar_usuario(
            nome=req.nome,
            email=req.email,
            senha=req.senha,
        )

        token = create_access_token(
            usuario["id"],
            auth_service.buscar_versao_token(usuario["id"]),
        )

        return {
            "access_token": token,
            "token_type": "bearer",
            "usuario": usuario,
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        if "duplicate key" in str(e).lower() or "23505" in str(e):
            raise HTTPException(
                status_code=409,
                detail="Este e-mail já está cadastrado.",
            )

        logger.exception("Erro inesperado em POST /auth/registrar")
        raise HTTPException(
            status_code=500,
            detail=MENSAGEM_ERRO_INESPERADO,
        )


@router.post("/login")
def login(req: LoginRequest, request: Request):
    limitar_requisicoes(request, "login", 10, 15 * 60)
    try:
        usuario = auth_service.autenticar_usuario(
            email=req.email,
            senha=req.senha,
        )

        if not usuario:
            raise HTTPException(
                status_code=401,
                detail="E-mail ou senha incorretos.",
            )

        token = create_access_token(
            usuario["id"],
            auth_service.buscar_versao_token(usuario["id"]),
        )

        return {
            "access_token": token,
            "token_type": "bearer",
            "usuario": usuario,
        }

    except HTTPException:
        raise
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    except Exception:
        logger.exception("Erro inesperado em POST /auth/login")
        raise HTTPException(
            status_code=500,
            detail=MENSAGEM_ERRO_INESPERADO,
        )


@router.get("/me")
def meu_usuario(
    usuario: dict = Depends(obter_usuario_autenticado),
):
    return {"usuario": usuario}


class AtualizarPerfilRequest(BaseModel):
    nome: str = Field(min_length=1, max_length=100)


@router.put("/perfil")
def atualizar_meu_perfil(
    req: AtualizarPerfilRequest,
    usuario: dict = Depends(obter_usuario_autenticado),
):
    try:
        usuario_atualizado = auth_service.atualizar_perfil(
            usuario_id=usuario["id"],
            nome=req.nome,
        )

        return {"usuario": usuario_atualizado}

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    except Exception:
        logger.exception("Erro inesperado em PUT /auth/perfil")
        raise HTTPException(
            status_code=500,
            detail=MENSAGEM_ERRO_INESPERADO,
        )

class AlterarSenhaRequest(BaseModel):
    senha_atual: str = Field(min_length=1, max_length=128)
    senha_nova: str = Field(min_length=8, max_length=128)

class ExcluirContaRequest(BaseModel):
    senha: str = Field(min_length=1, max_length=128)


@router.post("/trocar-senha")
def trocar_senha(
    req: AlterarSenhaRequest,
    usuario: dict = Depends(obter_usuario_autenticado),
):
    try:
        if not req.senha_nova:
            raise ValueError("A nova senha não pode ser vazia.")

        auth_service.alterar_senha(
            usuario_id=usuario["id"],
            senha_atual=req.senha_atual,
            senha_nova=req.senha_nova,
        )

        novo_token = create_access_token(
            usuario["id"],
            auth_service.buscar_versao_token(usuario["id"]),
        )

        return {
            "ok": True,
            "access_token": novo_token,
            "token_type": "bearer",
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    except Exception:
        logger.exception("Erro inesperado em POST /auth/trocar-senha")
        raise HTTPException(status_code=500, detail=MENSAGEM_ERRO_INESPERADO)


@router.post("/excluir-conta")
def excluir_conta(
    req: ExcluirContaRequest,
    usuario: dict = Depends(obter_usuario_autenticado),
):
    try:
        auth_service.excluir_usuario(
            usuario_id=usuario["id"],
            senha=req.senha,
        )

        return {"ok": True}

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    except Exception:
        logger.exception("Erro inesperado em POST /auth/excluir-conta")
        raise HTTPException(status_code=500, detail=MENSAGEM_ERRO_INESPERADO)

@router.post("/avatar")
async def enviar_avatar(
    request: Request,
    arquivo: UploadFile = File(...),
    usuario: dict = Depends(obter_usuario_autenticado),
):
    try:
        limitar_requisicoes(request, "avatar", 5, 15 * 60)
        foto_perfil = await run_in_threadpool(
            auth_service.upload_avatar,
            usuario_id=usuario["id"],
            arquivo=arquivo,
        )

        return {"foto_perfil": foto_perfil}

    except HTTPException:
        raise

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    except Exception:
        logger.exception("Erro inesperado em POST /auth/avatar")
        raise HTTPException(
            status_code=500,
            detail=MENSAGEM_ERRO_INESPERADO,
        )

    finally:
        await arquivo.close()
