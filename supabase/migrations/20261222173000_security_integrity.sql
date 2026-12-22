-- Integridade referencial, operações transacionais e invalidação de sessões.
-- Execute uma vez no Supabase SQL Editor antes de atualizar o backend.

BEGIN;

ALTER TABLE public.usuarios
    ADD COLUMN IF NOT EXISTS token_version integer NOT NULL DEFAULT 0;

-- Curtidas sem usuário ou sem tablatura são inválidas.
DELETE FROM public.curtidas
WHERE usuario_id IS NULL OR tablatura_id IS NULL;

ALTER TABLE public.curtidas
    ALTER COLUMN usuario_id SET NOT NULL,
    ALTER COLUMN tablatura_id SET NOT NULL;

-- Deduplica curtidas mantendo o registro de maior id.
DELETE FROM public.curtidas antiga
USING public.curtidas mais_recente
WHERE antiga.usuario_id = mais_recente.usuario_id
  AND antiga.tablatura_id = mais_recente.tablatura_id
  AND antiga.usuario_id IS NOT NULL
  AND antiga.tablatura_id IS NOT NULL
  AND antiga.id < mais_recente.id;

CREATE UNIQUE INDEX IF NOT EXISTS curtidas_usuario_tablatura_uidx
    ON public.curtidas (usuario_id, tablatura_id);

-- Deduplica avaliações mantendo a mais recente por usuário/MIDI.
DELETE FROM public.avaliacoes_midi antiga
USING public.avaliacoes_midi mais_recente
WHERE antiga.usuario_id = mais_recente.usuario_id
  AND antiga.midi_id = mais_recente.midi_id
  AND (
      antiga.created_at < mais_recente.created_at
      OR (
          antiga.created_at = mais_recente.created_at
          AND antiga.id < mais_recente.id
      )
  );

CREATE UNIQUE INDEX IF NOT EXISTS avaliacoes_midi_usuario_midi_uidx
    ON public.avaliacoes_midi (usuario_id, midi_id);

-- Remove avaliações órfãs e adiciona a FK que faltava para usuarios.
DELETE FROM public.avaliacoes_midi avaliacao
WHERE NOT EXISTS (
    SELECT 1 FROM public.usuarios usuario
    WHERE usuario.id = avaliacao.usuario_id
);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'avaliacoes_midi_usuario_id_fkey'
          AND conrelid = 'public.avaliacoes_midi'::regclass
    ) THEN
        ALTER TABLE public.avaliacoes_midi
            ADD CONSTRAINT avaliacoes_midi_usuario_id_fkey
            FOREIGN KEY (usuario_id)
            REFERENCES public.usuarios(id)
            ON DELETE CASCADE;
    END IF;
END;
$$;

-- arquivo_midi é nome de exibição, não identificador único. A identidade do
-- objeto armazenado é o path aleatório gerado pelo backend.
DO $$
DECLARE
    restricao record;
BEGIN
    FOR restricao IN
        SELECT conname
        FROM pg_constraint
        WHERE conrelid = 'public.arquivos_midi'::regclass
          AND contype = 'u'
          AND pg_get_constraintdef(oid) = 'UNIQUE (arquivo_midi)'
    LOOP
        EXECUTE format(
            'ALTER TABLE public.arquivos_midi DROP CONSTRAINT %I',
            restricao.conname
        );
    END LOOP;
END;
$$;

CREATE UNIQUE INDEX IF NOT EXISTS arquivos_midi_path_uidx
    ON public.arquivos_midi (path)
    WHERE path IS NOT NULL;

CREATE OR REPLACE FUNCTION public.excluir_tablatura_segura(
    p_tablatura_id bigint,
    p_usuario_id bigint
)
RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
    v_tablatura_id bigint;
BEGIN
    SELECT id INTO v_tablatura_id
    FROM public.tablaturas
    WHERE id = p_tablatura_id
      AND usuario_id = p_usuario_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN false;
    END IF;

    DELETE FROM public.curtidas
    WHERE tablatura_id = v_tablatura_id;

    DELETE FROM public.tablaturas
    WHERE id = v_tablatura_id
      AND usuario_id = p_usuario_id;

    RETURN FOUND;
END;
$$;

CREATE OR REPLACE FUNCTION public.registrar_avaliacao_midi_segura(
    p_usuario_id bigint,
    p_midi_id bigint,
    p_nota numeric
)
RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    IF p_nota IS NULL OR p_nota < 1 OR p_nota > 5 THEN
        RAISE EXCEPTION 'A nota deve estar entre 1 e 5.';
    END IF;

    IF NOT EXISTS (SELECT 1 FROM public.usuarios WHERE id = p_usuario_id)
       OR NOT EXISTS (SELECT 1 FROM public.arquivos_midi WHERE id = p_midi_id) THEN
        RETURN false;
    END IF;

    INSERT INTO public.avaliacoes_midi (usuario_id, midi_id, nota, created_at)
    VALUES (p_usuario_id, p_midi_id, p_nota, now())
    ON CONFLICT (usuario_id, midi_id)
    DO UPDATE SET
        nota = EXCLUDED.nota,
        created_at = EXCLUDED.created_at;

    RETURN true;
END;
$$;

CREATE OR REPLACE FUNCTION public.criar_solicitacao_recuperacao(
    p_usuario_id bigint,
    p_token_hash text,
    p_expires_at timestamptz
)
RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
    v_ultima_solicitacao timestamptz;
BEGIN
    IF p_token_hash IS NULL OR length(p_token_hash) <> 64
       OR p_expires_at IS NULL OR p_expires_at <= now() THEN
        RETURN false;
    END IF;

    PERFORM 1 FROM public.usuarios
    WHERE id = p_usuario_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN false;
    END IF;

    SELECT max(created_at) INTO v_ultima_solicitacao
    FROM public.password_resets
    WHERE usuario_id = p_usuario_id;

    IF v_ultima_solicitacao IS NOT NULL
       AND v_ultima_solicitacao > now() - interval '2 minutes' THEN
        RETURN false;
    END IF;

    UPDATE public.password_resets
    SET used = true
    WHERE usuario_id = p_usuario_id AND used = false;

    INSERT INTO public.password_resets (usuario_id, token_hash, expires_at, used)
    VALUES (p_usuario_id, p_token_hash, p_expires_at, false);

    RETURN true;
END;
$$;

CREATE OR REPLACE FUNCTION public.redefinir_senha_com_token(
    p_token_hash text,
    p_senha_hash text
)
RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
    v_usuario_id bigint;
    v_reset_id uuid;
BEGIN
    SELECT usuario_id INTO v_usuario_id
    FROM public.password_resets
    WHERE token_hash = p_token_hash
      AND used = false
      AND expires_at > now();

    IF NOT FOUND THEN
        RETURN false;
    END IF;

    PERFORM 1 FROM public.usuarios
    WHERE id = v_usuario_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN false;
    END IF;

    SELECT id INTO v_reset_id
    FROM public.password_resets
    WHERE token_hash = p_token_hash
      AND usuario_id = v_usuario_id
      AND used = false
      AND expires_at > now()
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN false;
    END IF;

    UPDATE public.usuarios
    SET senha = p_senha_hash,
        token_version = token_version + 1
    WHERE id = v_usuario_id;

    IF NOT FOUND THEN
        RETURN false;
    END IF;

    UPDATE public.password_resets
    SET used = true
    WHERE usuario_id = v_usuario_id AND used = false;

    RETURN true;
END;
$$;

DROP FUNCTION IF EXISTS public.alterar_senha_com_sessao(bigint, text);

CREATE OR REPLACE FUNCTION public.alterar_senha_com_sessao_verificada(
    p_usuario_id bigint,
    p_senha_hash_atual text,
    p_senha_hash_novo text
)
RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    UPDATE public.usuarios
    SET senha = p_senha_hash_novo,
        token_version = token_version + 1
    WHERE id = p_usuario_id
      AND senha = p_senha_hash_atual;

    RETURN FOUND;
END;
$$;

DROP FUNCTION IF EXISTS public.excluir_usuario_com_dados(bigint);

CREATE OR REPLACE FUNCTION public.excluir_usuario_com_dados_verificada(
    p_usuario_id bigint,
    p_senha_hash_atual text
)
RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
    v_usuario_id bigint;
BEGIN
    SELECT id INTO v_usuario_id
    FROM public.usuarios
    WHERE id = p_usuario_id
      AND senha = p_senha_hash_atual
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN false;
    END IF;

    DELETE FROM public.curtidas
    WHERE usuario_id = v_usuario_id
       OR tablatura_id IN (
            SELECT id FROM public.tablaturas WHERE usuario_id = v_usuario_id
       );

    DELETE FROM public.tablaturas WHERE usuario_id = v_usuario_id;
    DELETE FROM public.password_resets WHERE usuario_id = v_usuario_id;
    DELETE FROM public.avaliacoes_midi WHERE usuario_id = v_usuario_id;
    DELETE FROM public.usuarios WHERE id = v_usuario_id;

    RETURN FOUND;
END;
$$;

-- Somente o backend (service_role) executa as funções privilegiadas.
REVOKE ALL ON FUNCTION public.excluir_tablatura_segura(bigint, bigint) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.registrar_avaliacao_midi_segura(bigint, bigint, numeric) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.criar_solicitacao_recuperacao(bigint, text, timestamptz) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.redefinir_senha_com_token(text, text) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.alterar_senha_com_sessao_verificada(bigint, text, text) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.excluir_usuario_com_dados_verificada(bigint, text) FROM PUBLIC, anon, authenticated;

GRANT EXECUTE ON FUNCTION public.excluir_tablatura_segura(bigint, bigint) TO service_role;
GRANT EXECUTE ON FUNCTION public.registrar_avaliacao_midi_segura(bigint, bigint, numeric) TO service_role;
GRANT EXECUTE ON FUNCTION public.criar_solicitacao_recuperacao(bigint, text, timestamptz) TO service_role;
GRANT EXECUTE ON FUNCTION public.redefinir_senha_com_token(text, text) TO service_role;
GRANT EXECUTE ON FUNCTION public.alterar_senha_com_sessao_verificada(bigint, text, text) TO service_role;
GRANT EXECUTE ON FUNCTION public.excluir_usuario_com_dados_verificada(bigint, text) TO service_role;

-- O RPC anterior de avaliações recebia usuario_id diretamente. Revoga
-- todas as sobrecargas antigas para impedir chamadas por clientes públicos.
DO $$
DECLARE
    funcao regprocedure;
BEGIN
    FOR funcao IN
        SELECT p.oid::regprocedure
        FROM pg_proc p
        JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public'
          AND p.proname = 'registrar_avaliacao_midi'
    LOOP
        EXECUTE format(
            'REVOKE ALL ON FUNCTION %s FROM PUBLIC, anon, authenticated',
            funcao
        );
    END LOOP;
END;
$$;

-- O frontend usa exclusivamente a API FastAPI. As tabelas ficam sem grants
-- para anon/authenticated; supabase_admin (service_role) continua autorizado.
ALTER TABLE public.usuarios ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.musicas ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.layouts_gaita ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.arquivos_midi ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.mapeamento_notas ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.tablaturas ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.curtidas ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.avaliacoes_midi ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.password_resets ENABLE ROW LEVEL SECURITY;

REVOKE ALL PRIVILEGES ON TABLE
    public.usuarios,
    public.musicas,
    public.layouts_gaita,
    public.arquivos_midi,
    public.mapeamento_notas,
    public.tablaturas,
    public.curtidas,
    public.avaliacoes_midi,
    public.password_resets
FROM anon, authenticated;

UPDATE storage.buckets
SET file_size_limit = 26214400
WHERE name = 'Arquivos MIDI';

UPDATE storage.buckets
SET file_size_limit = 5242880
WHERE name = 'Fotos de perfil';

-- Arquivos MIDI devem ser entregues pela API autenticada, não por URL pública.
UPDATE storage.buckets
SET public = false
WHERE name = 'Arquivos MIDI';

DO $$
DECLARE
    v_bucket_id text;
BEGIN
    SELECT id INTO v_bucket_id
    FROM storage.buckets
    WHERE name = 'Arquivos MIDI';

    IF v_bucket_id IS NOT NULL THEN
        DROP POLICY IF EXISTS "deny_client_access_to_midi_bucket"
            ON storage.objects;

        EXECUTE format(
            'CREATE POLICY "deny_client_access_to_midi_bucket" '
            || 'ON storage.objects AS RESTRICTIVE FOR ALL '
            || 'TO anon, authenticated '
            || 'USING (bucket_id <> %L) '
            || 'WITH CHECK (bucket_id <> %L)',
            v_bucket_id,
            v_bucket_id
        );
    END IF;
END;
$$;

COMMIT;
