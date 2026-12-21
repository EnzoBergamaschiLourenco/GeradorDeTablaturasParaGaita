
import { requisicaoApi } from './apiService';

export async function buscarTonsPorTipo(tipo) {
  try {
    const params = new URLSearchParams();

    if (tipo) {
      params.set('tipo', tipo);
    }

    const query = params.toString();
    const resposta = await requisicaoApi(
      `/layouts-gaita/tons${query ? `?${query}` : ''}`
    );

    return {
      data: resposta.tons,
      error: null
    };
  } catch (error) {
    return {
      data: null,
      error
    };
  }
}

export async function buscarLayoutPorTomETipo({ tom, tipo }) {
  try {
    const params = new URLSearchParams({ tom, tipo });

    const resposta = await requisicaoApi(
      `/layouts-gaita/por-tom?${params.toString()}`
    );

    return {
      data: resposta.layout,
      error: null
    };
  } catch (error) {
    return {
      data: null,
      error
    };
  }
}
