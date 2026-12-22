import threading
import time

from fastapi import HTTPException, Request


_lock = threading.Lock()
_janelas: dict[tuple[str, str], tuple[float, int, int]] = {}
_chamadas = 0


def limitar_requisicoes(
    request: Request,
    chave: str,
    limite: int,
    janela_segundos: int,
) -> None:
    """
    Limita tentativas por endereço IP e operação.

    O estado é mantido em memória; mantenha um único worker enquanto
    este mecanismo for utilizado. Em produção atrás de proxy, configure
    o servidor para encaminhar corretamente o endereço do cliente.
    """
    global _chamadas

    if limite < 1 or janela_segundos < 1:
        raise RuntimeError("Configuração inválida de limite de requisições.")

    ip = request.client.host if request.client else "desconhecido"
    chave_janela = (chave, ip)
    agora = time.monotonic()
    retry_after = 0

    with _lock:
        inicio, quantidade, duracao = _janelas.get(
            chave_janela,
            (agora, 0, janela_segundos),
        )

        if agora - inicio >= janela_segundos:
            inicio = agora
            quantidade = 0

        if quantidade >= limite:
            retry_after = max(
                1,
                int(janela_segundos - (agora - inicio)),
            )
        else:
            _janelas[chave_janela] = (
                inicio,
                quantidade + 1,
                janela_segundos,
            )

        _chamadas += 1

        # Evita crescimento indefinido do dicionário em servidores expostos.
        if _chamadas % 256 == 0 and len(_janelas) > 4096:
            expiradas = [
                chave_atual
                for chave_atual, (inicio_atual, _, duracao_atual)
                in _janelas.items()
                if agora - inicio_atual >= duracao_atual
            ]
            for chave_atual in expiradas:
                _janelas.pop(chave_atual, None)

    if retry_after:
        raise HTTPException(
            status_code=429,
            detail="Muitas tentativas. Aguarde antes de tentar novamente.",
            headers={"Retry-After": str(retry_after)},
        )
