
import logging
import os
import time

from core.paths import ARQUIVOS_PATH, _garantir_dentro_da_raiz

logger = logging.getLogger(__name__)

TEMPO_MAXIMO_ARQUIVO_SEGUNDOS = 24 * 60 * 60


def registrar_acesso(caminho: str) -> None:
    """Atualiza a data de modificação para registrar o uso do arquivo."""
    if os.path.islink(caminho):
        return

    caminho_seguro = _garantir_dentro_da_raiz(caminho)

    if os.path.isfile(caminho_seguro):
        os.utime(caminho_seguro, None)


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

                    if agora - os.path.getmtime(caminho_seguro) >= TEMPO_MAXIMO_ARQUIVO_SEGUNDOS:
                        os.remove(caminho_seguro)
                        removidos += 1

                except FileNotFoundError:
                    continue
                except OSError:
                    logger.exception("Erro ao remover arquivo temporário: %s", caminho)

            # Remove somente diretórios vazios, nunca a raiz.
            if pasta_segura != raiz_real:
                try:
                    os.rmdir(pasta_segura)
                except OSError:
                    pass

        except (ValueError, FileNotFoundError):
            continue

    if removidos:
        logger.info("Limpeza MIDI: %s arquivo(s) temporário(s) removido(s).", removidos)

    return removidos

def remover_arquivo_temporario(caminho: str) -> None:
    """Remove um arquivo derivado, desde que esteja dentro da raiz permitida."""
    try:
        if os.path.islink(caminho):
            return

        caminho_seguro = _garantir_dentro_da_raiz(caminho)

        if os.path.isfile(caminho_seguro):
            os.remove(caminho_seguro)

    except FileNotFoundError:
        pass
    except (ValueError, OSError):
        logger.exception(
            "Erro ao remover arquivo derivado: %s",
            caminho
        )