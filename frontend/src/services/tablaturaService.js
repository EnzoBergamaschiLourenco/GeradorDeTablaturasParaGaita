
import { requisicaoApi } from './apiService';

function resultadoErro(error) {
  return { data: null, error };
}

async function executar(callback) {
  try {
    const data = await callback();
    return { data, error: null };
  } catch (error) {
    return resultadoErro(error);
  }
}

// Busca tablaturas com os filtros da tela de pesquisa.
export async function buscarTablaturas({
  musicaIds = null,
  usuarioIds = null,
  tom = '',
  tipo = ''
} = {}) {
  if (
    (Array.isArray(musicaIds) && musicaIds.length === 0) ||
    (Array.isArray(usuarioIds) && usuarioIds.length === 0)
  ) {
    return { data: [], error: null };
  }

  return executar(async () => {
    const params = new URLSearchParams();

    if (Array.isArray(musicaIds)) {
      musicaIds.forEach(id => params.append('musica_ids', id));
    }

    if (Array.isArray(usuarioIds)) {
      usuarioIds.forEach(id => params.append('usuario_ids', id));
    }

    if (tom) params.set('tom', tom);
    if (tipo) params.set('tipo', tipo);

    const query = params.toString();
    const resposta = await requisicaoApi(`/tablaturas${query ? `?${query}` : ''}`);
    return Array.isArray(resposta.tablaturas) ? resposta.tablaturas : [];
  });
}

// Busca uma tablatura específica.
export async function buscarTablaturaPorId(id) {
  return executar(async () => {
    const resposta = await requisicaoApi(`/tablaturas/${id}`);
    return resposta.tablatura || null;
  });
}

// Retorna a quantidade de curtidas.
export async function contarCurtidas(tablaturaId) {
  const resultado = await executar(() =>
    requisicaoApi(`/tablaturas/${tablaturaId}/curtidas/contagem`)
  );

  return {
    count: resultado.data?.total ?? null,
    error: resultado.error
  };
}

// Consulta se o usuário autenticado curtiu a tablatura.
export async function usuarioCurtiu({ tablaturaId }) {
  const resultado = await executar(() =>
    requisicaoApi(`/tablaturas/${tablaturaId}/curtidas/minha`)
  );

  return {
    data: resultado.data?.curtiu ?? false,
    error: resultado.error
  };
}

// Remove a curtida do usuário autenticado.
export async function removerCurtida({ tablaturaId }) {
  return executar(() =>
    requisicaoApi(`/tablaturas/${tablaturaId}/curtidas`, {
      method: 'DELETE'
    })
  );
}

// Adiciona a curtida do usuário autenticado.
export async function adicionarCurtida({ tablaturaId }) {
  return executar(() =>
    requisicaoApi(`/tablaturas/${tablaturaId}/curtidas`, {
      method: 'POST'
    })
  );
}

// Atualiza o texto, desde que o usuário autenticado seja o autor.
export async function atualizarTextoTablatura({ id, tablatura }) {
  return executar(() =>
    requisicaoApi(`/tablaturas/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ tablatura })
    })
  );
}

// Exclui a tablatura do usuário autenticado.
export async function excluirTablatura(id) {
  return executar(() =>
    requisicaoApi(`/tablaturas/${id}`, {
      method: 'DELETE'
    })
  );
}

// Cria a tablatura. O backend obtém usuario_id pelo JWT.
export async function salvarNovaTablatura({
  tablatura,
  data,
  midiId,
  musicaId,
  gaitaId
}) {
  return executar(async () => {
    const resposta = await requisicaoApi('/tablaturas', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        tablatura,
        data,
        midi_id: midiId,
        musica_id: musicaId,
        gaita_id: gaitaId
      })
    });

    return resposta.tablatura || null;
  });
}

// Busca a avaliação atual do usuário para um arquivo MIDI.
export async function buscarMinhaAvaliacaoMidi(midiId) {
  return executar(async () => {
    const resposta = await requisicaoApi(
      `/tablaturas/avaliacoes-midi/${midiId}/minha`
    );
    return resposta.avaliacao || null;
  });
}

// Registra a avaliação vinculada ao usuário autenticado.
export async function avaliarMidi({ midiId, nota }) {
  return executar(() =>
    requisicaoApi(`/tablaturas/avaliacoes-midi/${midiId}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ nota })
    })
  );
}
