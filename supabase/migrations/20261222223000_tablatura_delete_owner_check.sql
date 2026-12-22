-- Separa a autorização da operação transacional de exclusão.
-- O backend valida a propriedade com base no usuário obtido pelo JWT.
-- Esta RPC só pode ser executada pelo papel service_role.

BEGIN;

CREATE OR REPLACE FUNCTION public.excluir_tablatura_segura(
    p_tablatura_id bigint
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
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN false;
    END IF;

    DELETE FROM public.curtidas
    WHERE tablatura_id = v_id;

    DELETE FROM public.tablaturas
    WHERE id = v_id;

    GET DIAGNOSTICS v_linhas = ROW_COUNT;
    RETURN v_linhas = 1;
END;
$$;

REVOKE ALL ON FUNCTION public.excluir_tablatura_segura(bigint)
    FROM PUBLIC, anon, authenticated;

GRANT EXECUTE ON FUNCTION public.excluir_tablatura_segura(bigint)
    TO service_role;

COMMIT;
