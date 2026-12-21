
import logging
import os
import threading
import time
from contextlib import contextmanager

from core.paths import ARQUIVOS_PATH, _garantir_dentro_da_raiz

logger = logging.getLogger(__name__)

TEMPO_MAXIMO_ARQUIVO_SEGUNDOS = 24 * 60 * 60

# Controle de arquivos utilizados simultaneamente.
_lock_arquivos = threading.RLock()
_arquivos_em_uso: dict[str, int] = {}
_locks_download: dict[str, threading.Lock] = {}


def _obter_caminho_seguro(caminho: str) -> str:
    if os.path.islink(caminho):
        raise ValueError("Links simbólicos não são permitidos.")

    return _garantir_dentro_da_raiz(caminho)

@contextmanager
@contextmanager
def arquivo_em_download(caminho: str):
    caminho_seguro = _obter_caminho_seguro(caminho)
    chave = os.path.normcase(os.path.realpath(caminho_seguro))

    with _lock_arquivos:
        lock = _locks_download.setdefault(chave, threading.Lock())

        _arquivos_em_uso[chave] = (
            _arquivos_em_uso.get(chave, 0) + 1
        )

    try:
        with lock:
            yield caminho_seguro

    finally:
        with _lock_arquivos:
            quantidade = _arquivos_em_uso.get(chave, 0)

            if quantidade <= 1:
                _arquivos_em_uso.pop(chave, None)
            else:
                _arquivos_em_uso[chave] = quantidade - 1
                  
def registrar_acesso(caminho: str) -> None:
    """Atualiza a data de modificação para registrar o uso do arquivo."""
    try:
        caminho_seguro = _obter_caminho_seguro(caminho)

        with _lock_arquivos:
            if os.path.isfile(caminho_seguro):
                os.utime(caminho_seguro, None)

    except FileNotFoundError:
        pass


@contextmanager
def arquivo_em_uso(caminho: str):
    """
    Registra que um arquivo está em uso durante toda a operação.
    A limpeza não poderá removê-lo enquanto o contexto estiver ativo.
    """
    caminho_seguro = _obter_caminho_seguro(caminho)
    chave = os.path.normcase(os.path.realpath(caminho_seguro))

    with _lock_arquivos:
        if not os.path.isfile(caminho_seguro):
            raise FileNotFoundError(caminho_seguro)

        _arquivos_em_uso[chave] = _arquivos_em_uso.get(chave, 0) + 1
        os.utime(caminho_seguro, None)

    try:
        yield caminho_seguro

    finally:
        with _lock_arquivos:
            quantidade = _arquivos_em_uso.get(chave, 0)

            if quantidade <= 1:
                _arquivos_em_uso.pop(chave, None)
            else:
                _arquivos_em_uso[chave] = quantidade - 1


def limpar_arquivos_temporarios() -> int:
    """Remove arquivos sem utilização há mais de 24 horas e pastas vazias."""
    os.makedirs(ARQUIVOS_PATH, exist_ok=True)

    agora = time.time()
    removidos = 0
    raiz_real = os.path.realpath(ARQUIVOS_PATH)

    for pasta, diretorios, arquivos in os.walk(
        ARQUIVOS_PATH,
        topdown=False,
        followlinks=False,
    ):
        try:
            pasta_segura = _garantir_dentro_da_raiz(pasta)

            for nome in arquivos:
                caminho = os.path.join(pasta, nome)

                try:
                    if os.path.islink(caminho):
                        continue

                    caminho_seguro = _garantir_dentro_da_raiz(caminho)
                    chave = os.path.normcase(os.path.realpath(caminho_seguro))

                    with _lock_arquivos:
                        if chave in _arquivos_em_uso:
                            continue

                        if (
                            agora - os.path.getmtime(caminho_seguro)
                            >= TEMPO_MAXIMO_ARQUIVO_SEGUNDOS
                        ):
                            os.remove(caminho_seguro)
                            removidos += 1

                except FileNotFoundError:
                    continue
                except (ValueError, OSError):
                    logger.exception(
                        "Erro ao remover arquivo temporário: %s",
                        caminho,
                    )

            if pasta_segura != raiz_real:
                try:
                    os.rmdir(pasta_segura)
                except OSError:
                    pass

        except (ValueError, FileNotFoundError):
            continue

    if removidos:
        logger.info(
            "Limpeza MIDI: %s arquivo(s) temporário(s) removido(s).",
            removidos,
        )

    return removidos


def remover_arquivo_temporario(caminho: str) -> None:
    """Remove um arquivo derivado, desde que não esteja em uso."""
    try:
        caminho_seguro = _obter_caminho_seguro(caminho)
        chave = os.path.normcase(os.path.realpath(caminho_seguro))

        with _lock_arquivos:
            if chave in _arquivos_em_uso:
                logger.warning(
                    "Remoção adiada: arquivo ainda está em uso: %s",
                    caminho,
                )
                return

            if os.path.isfile(caminho_seguro):
                os.remove(caminho_seguro)

    except FileNotFoundError:
        pass
    except (ValueError, OSError):
        logger.exception("Erro ao remover arquivo derivado: %s", caminho)
