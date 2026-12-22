import { useState } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import CustomModal from '../components/CustomModal';
import TopBar, { TOPBAR_CLEARANCE } from '../components/TopBar';
import { useAnimatedNavigate, fadeStyle } from '../hooks/useAnimatedNavigate';
import { useIsCompactBar } from '../hooks/useMediaQuery';
import { useCarregamentoMinimo, usePontinhos } from '../hooks/useCarregamento';
import { useModal } from '../hooks/useModal';
import { redefinirSenha } from '../services/authApiService';
import { REGRAS_SENHA, requisitosNaoAtendidos, senhaAtendeRequisitos } from '../utils/senha';

// Página aberta pelo link do e-mail de redefinição (/RedefinirSenha?token=...).
// Espelha a seção "nova senha" do popup de troca de senha do Perfil (checklist
// ao vivo + bordas verde/vermelha + confirmação) dentro do mesmo card usado no
// Login.

const bordaValida = { border: '2px solid var(--color-success)' };
const bordaInvalida = { border: '2px solid var(--color-danger)' };

// Botão de olho (mostrar/ocultar) — cada campo com seu próprio estado.
function BotaoOlho({ mostrar, onToggle }) {
  return (
    <button
      type="button"
      onClick={onToggle}
      style={eyeButtonStyle}
      aria-label={mostrar ? 'Ocultar senha' : 'Mostrar senha'}
      title={mostrar ? 'Ocultar senha' : 'Mostrar senha'}
    >
      {mostrar ? (
        <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7-11-7-11-7z" />
          <circle cx="12" cy="12" r="3" />
        </svg>
      ) : (
        <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M17.94 17.94A10.94 10.94 0 0 1 12 19c-7 0-11-7-11-7a18.5 18.5 0 0 1 5.06-5.94M9.9 4.24A10.94 10.94 0 0 1 12 5c7 0 11 7 11 7a18.5 18.5 0 0 1-2.16 3.19M14.12 14.12a3 3 0 1 1-4.24-4.24" />
          <line x1="1" y1="1" x2="23" y2="23" />
        </svg>
      )}
    </button>
  );
}

export default function RedefinirSenha() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get('token') || '';
  const navigate = useNavigate();

  const { modalConfig, showAlert, closeModal } = useModal();
  const { expanded, contentVisible, navigateAnimated } = useAnimatedNavigate(true);
  // Mesmo recuo lateral da barra de menu (20px, ou 12px em telas estreitas).
  const compact = useIsCompactBar();
  const recuoLateral = compact ? 12 : 20;

  const [senhaNova, setSenhaNova] = useState('');
  const [senhaConfirmacao, setSenhaConfirmacao] = useState('');
  const [mostrarNova, setMostrarNova] = useState(false);
  const [mostrarConfirmacao, setMostrarConfirmacao] = useState(false);

  const [loading, setLoading] = useState(false);
  const processandoMin = useCarregamentoMinimo(loading);
  const pontos = usePontinhos(processandoMin);

  // 'form' | 'sucesso' | 'invalido'. 'invalido' cobre tanto link ausente na
  // URL quanto o backend recusando o token (expirado / já usado).
  const [estado, setEstado] = useState(token ? 'form' : 'invalido');

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (requisitosNaoAtendidos(senhaNova).length > 0) {
      showAlert('A nova senha não atende a todos os requisitos.', 'Senha inválida', 'error');
      return;
    }
    if (senhaConfirmacao !== senhaNova) {
      showAlert('A confirmação de senha não é igual à nova senha digitada.', 'Senhas não conferem', 'error');
      return;
    }

    setLoading(true);
    try {
      await redefinirSenha({
        token,
        senha: senhaNova
      });
      localStorage.removeItem('access_token');
      localStorage.removeItem('usuarioLogado');
      setEstado('sucesso');
    } catch (err) {
      // 400 do backend => link inválido/expirado. Qualquer outra falha
      // (rede, 500) => mensagem genérica, mantendo o formulário aberto.
      if (/inv[aá]lid|expirad/i.test(err.message)) {
        setEstado('invalido');
      } else {
        showAlert('Não foi possível redefinir a senha. Tente novamente.', 'Erro', 'error');
      }
    } finally {
      setLoading(false);
    }
  };

  const bordaNova = senhaNova === ''
    ? {}
    : senhaAtendeRequisitos(senhaNova) ? bordaValida : bordaInvalida;

  const bordaConfirmacao = senhaConfirmacao === ''
    ? {}
    : senhaConfirmacao === senhaNova ? bordaValida : bordaInvalida;

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        backgroundColor: 'var(--color-bg-page)',
        fontFamily: 'Arial, sans-serif',
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'flex-start',
        paddingTop: `${TOPBAR_CLEARANCE}px`,
        paddingLeft: `${recuoLateral}px`,
        paddingRight: `${recuoLateral}px`,
        boxSizing: 'border-box',
        overflowY: 'auto'
      }}
    >
      <TopBar expanded={expanded} navigateAnimated={navigateAnimated} />
      <CustomModal
        isOpen={modalConfig.isOpen}
        title={modalConfig.title}
        message={modalConfig.message}
        type={modalConfig.type}
        onConfirm={modalConfig.onConfirm}
        confirmLabel={modalConfig.confirmLabel}
        onClose={closeModal}
      />

      <div
        style={{
          width: '100%',
          maxWidth: '420px',
          backgroundColor: 'var(--color-bg-card)',
          padding: 'clamp(24px, 6vw, 40px)',
          borderRadius: '24px',
          boxShadow: '0 15px 40px var(--shadow-card)',
          textAlign: 'center',
          ...fadeStyle(contentVisible)
        }}
      >
        <h1 style={{ color: 'var(--color-primary)', fontSize: 'clamp(24px, 6vw, 40px)', margin: '0 0 12px' }}>
          Redefinir senha
        </h1>

        {estado === 'sucesso' && (
          <>
            <p style={{ color: 'var(--color-text-main)', marginBottom: '20px' }}>
              Senha redefinida com sucesso! Agora é só entrar com a nova senha.
            </p>
            <button style={buttonStyle} onClick={() => navigate('/Login')}>
              Ir para o login
            </button>
          </>
        )}

        {estado === 'invalido' && (
          <>
            <p style={{ color: 'var(--color-text-main)', marginBottom: '20px' }}>
              Este link de redefinição é inválido ou expirou. Peça um novo na tela de login,
              em "Esqueci minha senha".
            </p>
            <button style={buttonStyle} onClick={() => navigate('/Login')}>
              Voltar ao login
            </button>
          </>
        )}

        {estado === 'form' && (
          <form onSubmit={handleSubmit} noValidate>
            <p style={{ color: 'var(--color-text-muted)', marginBottom: '20px' }}>
              Escolha uma nova senha para a sua conta.
            </p>

            <div style={{ position: 'relative', marginBottom: 0 }}>
              <input
                type={mostrarNova ? 'text' : 'password'}
                placeholder="Nova senha"
                value={senhaNova}
                onChange={(e) => setSenhaNova(e.target.value.replace(/\s/g, ''))}
                style={{ ...inputStyle, marginBottom: 0, paddingRight: '44px', ...bordaNova }}
              />
              <BotaoOlho mostrar={mostrarNova} onToggle={() => setMostrarNova(!mostrarNova)} />
            </div>

            {/* Checklist ao vivo da política de senha (utils/senha.js) — mesma
                usada no cadastro e na troca de senha do Perfil. */}
            <ul style={checklistStyle}>
              {REGRAS_SENHA.map((regra) => {
                const ok = regra.teste(senhaNova);
                const cor = senhaNova === ''
                  ? 'var(--color-text-muted)'
                  : ok ? 'var(--color-text-success)' : 'var(--color-text-danger-strong)';
                return (
                  <li key={regra.chave} style={{ color: cor }}>
                    {senhaNova === '' ? '•' : ok ? '✓' : '✗'} {regra.label}
                  </li>
                );
              })}
            </ul>

            <div style={{ position: 'relative', marginBottom: 0 }}>
              <input
                type={mostrarConfirmacao ? 'text' : 'password'}
                placeholder="Confirmar nova senha"
                value={senhaConfirmacao}
                onChange={(e) => setSenhaConfirmacao(e.target.value.replace(/\s/g, ''))}
                style={{ ...inputStyle, marginBottom: 0, paddingRight: '44px', ...bordaConfirmacao }}
              />
              <BotaoOlho mostrar={mostrarConfirmacao} onToggle={() => setMostrarConfirmacao(!mostrarConfirmacao)} />
            </div>
            {senhaConfirmacao !== '' && senhaConfirmacao !== senhaNova && (
              <p style={{ color: 'var(--color-text-danger-strong)', fontSize: '12.5px', margin: '6px 0 0' }}>
                As senhas não conferem.
              </p>
            )}

            <button type="submit" disabled={processandoMin} style={{ ...buttonStyle, marginTop: '18px' }}>
              {processandoMin ? `Salvando${pontos}` : 'Salvar nova senha'}
            </button>
          </form>
        )}

        <p
          style={{ ...linkStyle, marginTop: '20px' }}
          onClick={() => navigate('/Login')}
        >
          Voltar ao login
        </p>
      </div>
    </div>
  );
}

/* ESTILOS — mesmos do card de Login (Login.jsx) */
const inputStyle = {
  width: '100%',
  padding: '14px',
  marginBottom: '12px',
  borderRadius: '12px',
  border: 'var(--border-width-base) solid var(--color-border)',
  outline: 'none',
  fontSize: '14px',
  boxSizing: 'border-box',
  backgroundColor: 'var(--color-bg-card)',
  color: 'var(--color-text-main)'
};

const buttonStyle = {
  width: '100%',
  padding: '14px',
  backgroundColor: 'var(--color-primary)',
  color: 'var(--color-text-on-primary)',
  border: 'none',
  borderRadius: '12px',
  cursor: 'pointer',
  fontWeight: 'bold',
  marginTop: '5px',
  boxShadow: '0 6px 18px var(--shadow-button-primary)'
};

const eyeButtonStyle = {
  position: 'absolute',
  right: '10px',
  top: '50%',
  transform: 'translateY(-50%)',
  background: 'none',
  border: 'none',
  padding: '4px',
  cursor: 'pointer',
  color: 'var(--color-text-muted)',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center'
};

const linkStyle = {
  color: 'var(--color-primary)',
  cursor: 'pointer',
  textDecoration: 'underline',
  fontSize: '13px',
  marginTop: '10px'
};

const checklistStyle = {
  listStyle: 'none',
  padding: 0,
  margin: '8px 0 14px',
  fontSize: '12.5px',
  textAlign: 'left',
  display: 'flex',
  flexDirection: 'column',
  gap: '3px'
};
