import { requisicaoApi } from './apiService';

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

export function urlTocarParte(midiPath, parteId) {
  return `${API_BASE_URL}/midi/play/${midiPath}?partes=${parteId}&_t=${Date.now()}`;
}

export async function buscarPartesMidi(midiPath) {
  return requisicaoApi(`/midi/partes/${midiPath}`);
}

export async function traduzirTablatura(payload) {
  return requisicaoApi('/midi/traduzir', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(payload)
  });
}