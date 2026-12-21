import { requisicaoApi } from './apiService';

// Chamadas ao backend FastAPI para o fluxo "esqueci a senha".
// Mesmo padrão de gaitaApiService.js: base configurável por VITE_API_BASE_URL,
// caindo no localhost de dev quando a variável não está definida.
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

// Dispara o e-mail de redefinição. O backend responde 200 mesmo quando o
// e-mail não está cadastrado (não revela isso), então aqui só interessa se a
// requisição foi entregue — a mensagem para o usuário é sempre genérica.
export async function pedirRedefinicaoSenha(email) {
  const res = await fetch(`${API_BASE_URL}/auth/esqueci-senha`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email })
  });
  return res.ok;
}


// Grava a nova senha usando o token recebido por e-mail.
// O backend é responsável por gerar o hash Argon2id.
export async function redefinirSenha({ token, senha }) {
  const res = await fetch(`${API_BASE_URL}/auth/redefinir-senha`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ token, senha })
  });

  const data = await res.json().catch(() => ({}));

  if (!res.ok) {
    throw new Error(data.detail || 'Não foi possível redefinir a senha.');
  }

  return data;
}

// Login: autentica no backend e recebe o JWT.
export async function loginUsuario({ email, senha }) {
  return requisicaoAuth('/login', { email, senha });
}

// Cadastro: cria a conta no backend e recebe o JWT.
export async function registrarUsuarioApi({
  nome,
  email,
  senha,
  foto_perfil = ''
}) {
  return requisicaoAuth('/registrar', {
    nome,
    email,
    senha,
    foto_perfil
  });
}

// Função compartilhada para chamadas de autenticação.
async function requisicaoAuth(endpoint, payload) {
  const res = await fetch(`${API_BASE_URL}/auth${endpoint}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });

  const data = await res.json().catch(() => ({}));

  if (!res.ok) {
    throw new Error(data.detail || 'Erro ao processar autenticação.');
  }

  return data;
}


export async function uploadAvatarApi(file) {
  const formData = new FormData();
  formData.append('arquivo', file);

  const resposta = await requisicaoApi('/auth/avatar', {
    method: 'POST',
    body: formData
  });

  return resposta.foto_perfil;
}
