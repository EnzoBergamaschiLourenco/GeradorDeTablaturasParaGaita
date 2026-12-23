import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.temp_storage import limpar_arquivos_temporarios
from routes import (
    midi_routes,
    auth_routes,
    gaita_layout_routes,
    busca_routes,
    musica_routes,
    tablatura_routes,
)

logger = logging.getLogger(__name__)

async def limpeza_periodica():
    while True:
        try:
            removidos = await asyncio.to_thread(
                limpar_arquivos_temporarios
            )

            if removidos:
                logger.info(
                    "Limpeza periódica concluída: %s arquivo(s).",
                    removidos,
                )

        except Exception:
            logger.exception(
                "Erro durante a limpeza periódica dos arquivos MIDI."
            )

        await asyncio.sleep(60 * 60)

@asynccontextmanager
async def lifespan(app: FastAPI):
    tarefa_limpeza = asyncio.create_task(limpeza_periodica())

    try:
        yield
    finally:
        tarefa_limpeza.cancel()

        try:
            await tarefa_limpeza
        except asyncio.CancelledError:
            pass

app = FastAPI(lifespan=lifespan)


@app.get("/health", include_in_schema=False)
def health_check():
    """Endpoint simples para health checks do container e do proxy."""
    return {"status": "ok"}

# --- CONFIGURAÇÃO DO CORS ---
# Em desenvolvimento, localhost:5173 é permitido por padrão. Em produção,
# configure explicitamente CORS_ORIGINS com a origem do frontend em produção.
_origens_configuradas = [
    o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()
]
_origens = _origens_configuradas or ["http://localhost:5173"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origens,
    allow_credentials=True,
    allow_methods=["*"], # Permite GET, POST, etc.
    allow_headers=["*"], # Permite todos os headers
)

app.include_router(busca_routes.router)
app.include_router(midi_routes.router)
app.include_router(auth_routes.router)
app.include_router(gaita_layout_routes.router)
app.include_router(musica_routes.router)
app.include_router(tablatura_routes.router)