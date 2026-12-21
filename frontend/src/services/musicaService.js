
import { requisicaoApi } from './apiService';

function resultadoErro(error) {
  return { data: null, error };
}

export async function buscarMusicasPorIds(ids) {
  if (!Array.isArray(ids) || ids.length === 0) {
    return { data: [], error: null };
  }

  try {
    const params = new URLSearchParams();
    ids.forEach((id) => params.append('ids', id));

    const resposta = await requisicaoApi(
      `/musicas/por-ids?${params.toString()}`
    );

    return { data: resposta.musicas, error: null };
  } catch (error) {
    return resultadoErro(error);
  }
}

export async function buscarMusicaExata({ nome, autor }) {
  try {
    const params = new URLSearchParams({ nome, autor });

    const resposta = await requisicaoApi(
      `/musicas/exata?${params.toString()}`
    );

    return { data: resposta.musica, error: null };
  } catch (error) {
    return resultadoErro(error);
  }
}

export async function criarMusica({ nome, autor, letra }) {
  try {
    const resposta = await requisicaoApi('/musicas', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ nome, autor, letra })
    });

    return {
      data: { id: resposta.musica.id },
      error: null
    };
  } catch (error) {
    return resultadoErro(error);
  }
}

export async function buscarArquivosMidiPorMusica(musicaId) {
  try {
    const resposta = await requisicaoApi(`/musicas/${musicaId}/midis`);

    return { data: resposta.midis, error: null };
  } catch (error) {
    return resultadoErro(error);
  }
}

export async function buscarAvaliacoesMidi(midiIds) {
  if (!Array.isArray(midiIds) || midiIds.length === 0) {
    return { data: [], error: null };
  }

  try {
    const params = new URLSearchParams();
    midiIds.forEach((id) => params.append('ids', id));

    const resposta = await requisicaoApi(
      `/midis/avaliacoes?${params.toString()}`
    );

    return { data: resposta.avaliacoes, error: null };
  } catch (error) {
    return resultadoErro(error);
  }
}

export async function uploadArquivoMidi({ musicaId, file }) {
  try {
    const formData = new FormData();
    formData.append('arquivo', file);

    const resposta = await requisicaoApi(
      `/musicas/${musicaId}/midis`,
      {
        method: 'POST',
        body: formData
      }
    );

    return { data: resposta.midi, error: null };
  } catch (error) {
    return resultadoErro(error);
  }
}
