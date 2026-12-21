import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes import midi_routes, auth_routes, gaita_layout_routes, busca_routes, musica_routes, tablatura_routes

app = FastAPI()

# --- CONFIGURAÇÃO DO CORS ---
# Origens liberadas: localhost:5173 (Vite dev) + as que estiverem em
# CORS_ORIGINS no .env (lista separada por vírgula), útil ao hospedar o front.
_origens = ["http://localhost:5173"] + [
    o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()
]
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