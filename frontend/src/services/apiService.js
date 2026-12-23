
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || (import.meta.env.DEV ? 'http://127.0.0.1:8000' : '');

/**
 * Realiza requisições ao backend incluindo o JWT, quando disponível.
 */
export async function requisicaoApi(endpoint, options = {}) {
  if (!API_BASE_URL && import.meta.env.PROD) {
    throw new Error('VITE_API_BASE_URL não foi configurada para esta versão.');
  }
  const token = localStorage.getItem('access_token');

  const headers = {
    ...options.headers,
  };

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(
      data.detail || `Erro na requisição (${response.status}).`
    );
  }

  return data;
}
