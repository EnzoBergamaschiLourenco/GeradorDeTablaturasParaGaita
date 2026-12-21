
import os

from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
SUPABASE_SECRET_KEY = os.getenv("SUPABASE_SECRET_KEY")

if not SUPABASE_URL:
    raise RuntimeError("SUPABASE_URL não configurada.")

if not SUPABASE_KEY:
    raise RuntimeError("SUPABASE_KEY não configurada.")

if not SUPABASE_SECRET_KEY:
    raise RuntimeError("SUPABASE_SECRET_KEY não configurada.")

# Cliente com chave pública: não deve ser usado para operações
# que dependam de privilégios administrativos.
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Cliente administrativo: acesso privilegiado, ignora RLS.
# Deve ser utilizado exclusivamente no backend.
supabase_admin = create_client(SUPABASE_URL, SUPABASE_SECRET_KEY)
