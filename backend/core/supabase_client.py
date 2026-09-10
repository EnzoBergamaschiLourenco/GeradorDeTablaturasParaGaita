import os

from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

# Client com a chave service_role (ignora RLS). Usado só pelas rotas de conta
# (routes/auth_routes.py): precisa dar UPDATE em `usuarios` e ler/gravar em
# `password_resets` — esta última sem nenhuma policy, invisível para a chave
# publishable do frontend. Mantenha SUPABASE_SECRET_KEY apenas no servidor.
_secret_key = os.getenv("SUPABASE_SECRET_KEY") or os.getenv("SUPABASE_KEY")
supabase_admin = create_client(os.getenv("SUPABASE_URL"), _secret_key)
