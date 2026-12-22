-- Operações transacionais para curtidas e exclusão de tablaturas.
-- Execute no SQL Editor do Supabase antes de publicar o backend que usa estas RPCs.

BEGIN;

CREATE OR REPLACE FUNCTION public.adicionar_curtida_segura(
    p_tablatura_id bigint,
    p_usuario_id bigint
)
RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM public.usuarios WHERE id = p_usuario_id)
       OR NOT EXISTS (SELECT 1 FROM public.tablaturas WHERE id = p_tablatura_id) THEN
        RETURN false;
    END IF;

    INSERT INTO public.curtidas (usuario_id, tablatura_id, bool_curtida)
    VALUES (p_usuario_id, p_tablatura_id, true)
    ON CONFLICT (usuario_id, tablatura_id)
    DO UPDATE SET bool_curtida = true;

    RETURN true;
END;
$$;

CREATE OR REPLACE FUNCTION public.remover_curtida_segura(
    p_tablatura_id bigint,
    p_usuario_id bigint
)
RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM public.usuarios WHERE id = p_usuario_id)
       OR NOT EXISTS (SELECT 1 FROM public.tablaturas WHERE id = p_tablatura_id) THEN
        RETURN false;
    END IF;

    DELETE FROM public.curtidas
    WHERE usuario_id = p_usuario_id
      AND tablatura_id = p_tablatura_id;

    RETURN true;
END;
$$;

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
    v_id bigint;
    v_linhas bigint;
BEGIN
    SELECT id INTO v_id
    FROM public.tablaturas
    WHERE id = p_tablatura_id
      AND usuario_id = p_usuario_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN false;
    END IF;

    DELETE FROM public.curtidas WHERE tablatura_id = v_id;
    DELETE FROM public.tablaturas
    WHERE id = v_id AND usuario_id = p_usuario_id;

    GET DIAGNOSTICS v_linhas = ROW_COUNT;
    RETURN v_linhas = 1;
END;
$$;

REVOKE ALL ON FUNCTION public.adicionar_curtida_segura(bigint, bigint) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.remover_curtida_segura(bigint, bigint) FROM PUBLIC, anon, authenticated;
REVOKE ALL ON FUNCTION public.excluir_tablatura_segura(bigint, bigint) FROM PUBLIC, anon, authenticated;

GRANT EXECUTE ON FUNCTION public.adicionar_curtida_segura(bigint, bigint) TO service_role;
GRANT EXECUTE ON FUNCTION public.remover_curtida_segura(bigint, bigint) TO service_role;
GRANT EXECUTE ON FUNCTION public.excluir_tablatura_segura(bigint, bigint) TO service_role;

COMMIT;
