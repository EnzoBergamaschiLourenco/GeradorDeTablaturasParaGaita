"""Envio de e-mails transacionais via SMTP (biblioteca padrão do Python).

Hoje só existe o e-mail de redefinição de senha. A configuração é 100% por
variáveis de ambiente (mesmo padrão de core/supabase_client.py):

    SMTP_HOST   ex.: smtp.gmail.com
    SMTP_PORT   ex.: 587  (STARTTLS)
    SMTP_USER   conta autenticada no servidor SMTP
    SMTP_PASS   senha de app (Gmail: exige verificação em 2 etapas)
    SMTP_FROM   remetente exibido (normalmente igual ao SMTP_USER)
"""

import os
import smtplib
import ssl
from email.message import EmailMessage


def _config():
    faltando = [
        chave
        for chave in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS", "SMTP_FROM")
        if not os.getenv(chave)
    ]
    if faltando:
        raise RuntimeError(f"SMTP não configurado — faltam: {', '.join(faltando)}")

    return {
        "host": os.getenv("SMTP_HOST"),
        "port": int(os.getenv("SMTP_PORT", "587")),
        "user": os.getenv("SMTP_USER"),
        "password": os.getenv("SMTP_PASS"),
        "sender": os.getenv("SMTP_FROM"),
    }


def enviar_email_redefinicao(destino: str, link: str) -> None:
    """Envia o e-mail com o link de redefinição.

    Levanta exceção se o envio falhar — quem chama (a rota, em background) é
    responsável por logar sem derrubar a resposta ao cliente.
    """
    cfg = _config()

    msg = EmailMessage()
    msg["Subject"] = "Redefinição de senha - HarmonicaTabs"
    msg["From"] = cfg["sender"]
    msg["To"] = destino
    msg.set_content(
        "Você pediu para redefinir sua senha no HarmonicaTabs.\n\n"
        f"Abra este link para escolher uma nova senha (expira em 30 minutos):\n{link}\n\n"
        "Se não foi você, pode ignorar este e-mail — sua senha continua a mesma."
    )

    contexto = ssl.create_default_context()
    with smtplib.SMTP(cfg["host"], cfg["port"]) as servidor:
        servidor.starttls(context=contexto)
        servidor.login(cfg["user"], cfg["password"])
        servidor.send_message(msg)
