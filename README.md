# Gerador de Tablaturas para Gaita

Aplicação web para criação, visualização e gerenciamento de tablaturas para gaita. O projeto utiliza **React + Vite** no frontend, **FastAPI** no backend e **Supabase** como serviço de banco de dados e armazenamento.

A autenticação e as operações da aplicação são intermediadas pelo backend. O frontend não acessa diretamente o Supabase.

## Tecnologias

- **Frontend:** React, Vite e React Router.
- **Backend:** Python, FastAPI e Uvicorn.
- **Banco de dados e Storage:** Supabase.
- **Autenticação da aplicação:** JWT (HS256).
- **Hash de senhas:** Argon2id, com compatibilidade para hashes SHA-256 antigos durante a migração.

## Pré-requisitos

Instale:

- Node.js (versão LTS recomendada).
- npm.
- Python 3.10 ou superior.
- Git.

## Estrutura geral

```text
/
├── frontend/
│   ├── src/
│   │   ├── main.jsx
│   │   ├── App.jsx
│   │   ├── pages/
│   │   └── services/
│   └── package.json
│
└── backend/
    ├── main.py
    ├── core/
    ├── routes/
    ├── services/
    └── midiarchives/
```

`frontend/src/main.jsx` é o ponto de entrada do React.  
`frontend/src/App.jsx` configura as rotas da interface.  
`backend/main.py` inicializa a aplicação FastAPI e registra os routers.

## Configuração das variáveis de ambiente

São utilizados arquivos de ambiente separados para frontend e backend. Não coloque chaves secretas em arquivos do frontend e não versione arquivos `.env` reais.

### 1. Backend

Crie `backend/.env`:

```env
# Supabase
SUPABASE_URL=https://SEU-PROJETO.supabase.co
SUPABASE_KEY=SUA_CHAVE_PUBLICA_DO_SUPABASE
SUPABASE_SECRET_KEY=SUA_SERVICE_ROLE_KEY

# Autenticação JWT
JWT_SECRET_KEY=GERE_UMA_CHAVE_ALEATORIA_LONGA
JWT_ACCESS_TOKEN_MINUTES=60

# E-mail de recuperação de senha
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=seu-email@gmail.com
SMTP_PASS=sua-senha-de-app
SMTP_FROM=seu-email@gmail.com

# Endereço do frontend usado nos links de recuperação
FRONTEND_BASE_URL=http://localhost:5173

# Origens adicionais permitidas pelo CORS (opcional)
# Separe múltiplas origens por vírgula.
# CORS_ORIGINS=https://seu-frontend.exemplo.com
```

#### Descrição das variáveis

| Variável | Obrigatória | Finalidade |
|---|---|---|
| `SUPABASE_URL` | Sim | URL do projeto Supabase. |
| `SUPABASE_KEY` | Sim | Chave pública usada pelo cliente padrão do backend. |
| `SUPABASE_SECRET_KEY` | Sim | Chave administrativa (`service_role`/secret), usada exclusivamente no backend. Ela possui privilégios elevados e ignora as políticas RLS. |
| `JWT_SECRET_KEY` | Sim | Chave privada usada para assinar e validar os tokens JWT. Deve ter pelo menos 32 caracteres. |
| `JWT_ACCESS_TOKEN_MINUTES` | Não | Duração do token de acesso em minutos. O padrão é 60. |
| `SMTP_HOST` | Para envio de recuperação de senha | Servidor SMTP. |
| `SMTP_PORT` | Para envio de recuperação de senha | Porta SMTP. |
| `SMTP_USER` | Para envio de recuperação de senha | Usuário da conta de e-mail. |
| `SMTP_PASS` | Para envio de recuperação de senha | Senha ou senha de aplicativo do provedor. |
| `SMTP_FROM` | Para envio de recuperação de senha | Remetente das mensagens. |
| `FRONTEND_BASE_URL` | Para links de recuperação | URL do frontend incluída nos links enviados por e-mail. |
| `CORS_ORIGINS` | Não | Origens adicionais autorizadas a acessar a API. Separe por vírgulas. |

Para gerar uma chave JWT aleatória no terminal:

```bash
py -c "import secrets; print(secrets.token_urlsafe(48))"
```

Copie o resultado para `JWT_SECRET_KEY`. Não reutilize exemplos ou chaves publicadas.

**Atenção à chave administrativa:** `SUPABASE_SECRET_KEY` nunca deve ser adicionada ao frontend, a variáveis `VITE_*`, ao Git ou a qualquer código executado no navegador. Como o cliente administrativo ignora RLS, as verificações de autenticação, autorização e propriedade dos registros precisam ser feitas pelo backend.

No Gmail, o envio SMTP normalmente exige verificação em duas etapas e uma senha de app. Use essa senha em `SMTP_PASS`, não a senha normal da conta.

## Executar localmente

### 1. Clonar o repositório

```bash
git clone https://github.com/EnzoBergamaschiLourenco/GeradorDeTablaturasParaGaita.git
cd GeradorDeTablaturasParaGaita
```

### 2. Preparar e iniciar o backend

Entre na pasta do backend:

```bash
cd backend
```

Crie o ambiente virtual:

```bash
py -m venv venv
```

Ative-o no Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

No Windows CMD:

```bat
venv\Scripts\activate.bat
```

Com o ambiente virtual ativado, instale as dependências do backend conforme o arquivo de dependências utilizado no projeto e configure o arquivo `.env` descrito acima.

Inicie a API em desenvolvimento:

```bash
py -m uvicorn main:app --reload
```

O modo `--reload` reinicia a aplicação quando detecta alterações nos arquivos Python. Ele é destinado ao desenvolvimento. Não combine `--reload` com `--workers`: o Uvicorn não permite usar essas duas opções juntas.

A API ficará disponível, por padrão, em:

```text
http://127.0.0.1:8000
```

A documentação interativa dos endpoints FastAPI fica em:

```text
http://127.0.0.1:8000/docs
```

### 3. Iniciar o frontend

Abra outro terminal e entre na pasta `frontend`, na raiz do repositório:

```bash
cd frontend
```

Instale as dependências:

```bash
npm install
```

Crie `frontend/.env.local`, conforme a seção de variáveis de ambiente, e inicie o Vite:

```bash
npm run dev
```

O endereço padrão do frontend é:

```text
http://localhost:5173
```

### 4. Inicialização da API em produção: manter um worker

Para iniciar a API sem o modo de recarga automática:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1
```

**Mantenha `--workers 1` enquanto o controle de arquivos temporários utilizar locks e registros em memória.**

O controle de arquivos em uso e a serialização de downloads são feitos por estruturas Python locais ao processo (`_arquivos_em_uso` e `_locks_download`). Se forem iniciados vários workers, cada processo terá suas próprias estruturas. Um worker poderá considerar um arquivo livre enquanto outro ainda o estiver utilizando, permitindo uma exclusão indevida durante leitura ou download.

Não aumente o número de workers até que esse controle seja substituído por um mecanismo compartilhado entre processos.

## Alterações recentes no backend

### Autenticação e autorização

- A API FastAPI passou a centralizar a autenticação e as operações da aplicação.
- A autenticação utiliza tokens JWT assinados com HS256.
- As senhas novas são armazenadas com hash Argon2id.
- Existe compatibilidade para verificar hashes SHA-256 antigos e migrá-los após uma autenticação válida.
- O backend identifica o usuário autenticado a partir do JWT.
- O frontend não deve enviar `usuarioId` como fonte de identidade ou autorização. O backend deve obter o ID do usuário autenticado pelo token e verificar a propriedade dos registros antes de permitir operações.
- Operações de cadastro, login, perfil, alteração e recuperação de senha, exclusão de conta e avatar são intermediadas pela API.

### Supabase

- O frontend não utiliza mais o SDK do Supabase nem acessa diretamente `supabase.from`, `supabase.storage` ou `supabase.auth`.
- O cliente Supabase é utilizado exclusivamente no backend.
- O cliente administrativo utiliza `SUPABASE_SECRET_KEY` e deve permanecer no servidor.
- Como o cliente administrativo ignora RLS, o backend precisa aplicar explicitamente as verificações de autorização e propriedade necessárias.

### Arquivos MIDI temporários

- Arquivos MIDI necessários ao processamento são baixados do Storage para o diretório local `backend/midiarchives`.
- O download é feito por arquivo temporário intermediário e substituição atômica, evitando que uma leitura encontre um download incompleto.
- Downloads simultâneos do mesmo caminho são serializados.
- Arquivos em leitura ou download são protegidos contra a rotina de limpeza.
- O acesso ao cache atualiza sua data de modificação.
- Arquivos sem utilização por 24 horas podem ser removidos pela limpeza periódica.
- A limpeza é iniciada junto com a API e executada novamente a cada hora.
- Arquivos MIDI derivados são removidos após o envio da resposta HTTP ou quando ocorre uma falha durante sua geração.
- A limpeza local atua somente dentro do diretório permitido. Ela não exclui os arquivos originais armazenados no Supabase.

## Migration SQL obrigatória antes de atualizar o backend

Execute uma única vez no **SQL Editor** do Supabase o arquivo:

`supabase/migrations/20261222173000_security_integrity.sql`

Faça um backup antes de executar. A migration:
- adiciona `usuarios.token_version`, usada para revogar JWTs após troca ou redefinição de senha;
- deduplica curtidas e avaliações e cria índices únicos por usuário/registro;
- adiciona a chave estrangeira de `avaliacoes_midi.usuario_id`;
- remove a unicidade global do nome de exibição `arquivos_midi.arquivo_midi` e torna o `path` único quando informado;
- cria RPCs transacionais para exclusão de tablaturas e contas, avaliação MIDI, alteração de senha e recuperação de senha.

As funções privilegiadas são executáveis apenas pelo papel `service_role`; o frontend não deve chamá-las diretamente.

O rate limiting e os locks de arquivos temporários são mantidos em memória. Mantenha `--workers 1` até substituir esses mecanismos por serviços compartilhados entre processos.

### Migrations complementares para ações sociais e exclusão

Execute no SQL Editor do Supabase, nesta ordem:

1. `supabase/migrations/20261222210000_social_actions.sql`
2. `supabase/migrations/20261222223000_tablatura_delete_owner_check.sql`

A primeira cria as RPCs seguras de curtir/descurtir e reforça o retorno transacional da exclusão de tablaturas. A segunda atualiza a RPC de exclusão para receber somente o ID da tablatura. Antes de chamá-la, o backend verifica diretamente no banco se o usuário autenticado pelo JWT é o proprietário. A RPC continua restrita ao papel `service_role` e remove curtidas e tablatura na mesma transação.

## Ajustar a polifonia do Magenta

Após instalar as dependências do frontend, localize:

```text
frontend/node_modules/@magenta/music/dist/magentamusic.js
```

Procure por `maxPolyphony:` e confira se o valor está definido como `1000`. Se uma reinstalação das dependências sobrescrever essa alteração, será necessário aplicá-la novamente.

## Observações de segurança

- Nunca versione `backend/.env` ou `frontend/.env.local`.
- Nunca exponha `SUPABASE_SECRET_KEY` ou `JWT_SECRET_KEY` no frontend.
- Não confie em IDs de usuário enviados pelo cliente para autorizar operações.
- Mantenha a API com um único worker enquanto os locks de arquivos forem locais ao processo.
- A auditoria de segurança do backend continua sendo uma atividade do projeto; a documentação das mudanças já realizadas não significa que todas as rotas, regras RLS e operações de Storage tenham sido definitivamente auditadas.


## Hospedagem no BigasHosting (VPS própria)

A implantação usa Docker Compose, sem Nginx, Caddy, domínio ou HTTPS. O site e a API ficam acessíveis diretamente pelo IP do servidor e por portas diferentes. O banco de dados e o Storage continuam no Supabase.

### Arquitetura

- Frontend React: container Node servindo o build estático com `serve`, porta interna 80.
- Backend FastAPI: container Python/Uvicorn, porta interna 8000, **um worker**.
- Cache e arquivos MIDI temporários: `/app/midiarchives` dentro do container, montado em volume Docker.
- Limpeza: o backend percorre esse diretório e remove arquivos após 24 horas sem acesso; a rotina roda periodicamente. O volume não impede a limpeza dos arquivos.
- Acesso público: `http://IP_DO_BIGASHOSTING:8081` (site) e `http://IP_DO_BIGASHOSTING:8000` (API).

### Arquivos de ambiente

São necessários somente **dois arquivos de exemplo**:

- `.env.example` na raiz: variáveis usadas pelo Docker Compose e a URL pública da API/frontend.
- `backend/.env.example`: credenciais do Supabase, JWT e SMTP, que ficam exclusivamente no servidor.

Não é necessário `frontend/.env.example`: o Docker Compose passa `VITE_API_BASE_URL` como argumento de build para o frontend.

### Preparação no BigasHosting

Instale Docker Engine e o plugin Docker Compose no Debian do servidor. Depois:

```bash
cd /opt
git clone https://github.com/EnzoBergamaschiLourenco/GeradorDeTablaturasParaGaita.git
cd GeradorDeTablaturasParaGaita
cp .env.example .env
cp backend/.env.example backend/.env
```

Edite o arquivo `.env` da raiz. Substitua `IP_PUBLICO` pelo IP pelo qual os usuários acessarão o servidor:

- `VITE_API_BASE_URL=http://IP_PUBLICO:8000`
- `FRONTEND_BASE_URL=http://IP_PUBLICO:8081`
- `CORS_ORIGINS=http://IP_PUBLICO:8081`
- `FRONTEND_PORT=8081`
- `BACKEND_PORT=8000`

Edite `backend/.env` e preencha as credenciais reais do Supabase, uma chave `JWT_SECRET_KEY` forte e os dados SMTP. Não coloque segredos no arquivo da raiz nem em variáveis `VITE_*`.

Gere uma chave JWT no servidor:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
chmod 600 .env backend/.env
```

### Verificar portas antes de subir

Antes de iniciar os containers, confira se as portas 8081 e 8000 estão livres no BigasHosting:

```bash
sudo ss -ltnp | grep -E ':(8000|8081)\\b' || true
docker ps --format 'table {{.Names}}\\t{{.Ports}}'
```

Se aparecer algum processo ou container usando uma dessas portas, escolha outras portas no arquivo `.env`. Por exemplo, se 8081 estiver ocupada, defina `FRONTEND_PORT=8082`; se 8000 estiver ocupada, defina `BACKEND_PORT=8001`. Atualize também as URLs `VITE_API_BASE_URL`, `FRONTEND_BASE_URL` e `CORS_ORIGINS` para refletir as portas escolhidas.

### Subir e atualizar

Valide as variáveis e a composição:

```bash
docker compose config
```

Suba os containers:

```bash
docker compose up -d --build
docker compose ps
docker compose logs -f --tail=100
```

Depois, acesse `http://IP_DO_BIGASHOSTING:8081`. A API estará em `http://IP_DO_BIGASHOSTING:8000` e o health check em `http://IP_DO_BIGASHOSTING:8000/health`.

Para atualizar após mudanças no GitHub:

```bash
git pull
docker compose up -d --build
```

Para parar os containers sem apagar o volume de arquivos MIDI:

```bash
docker compose down
```

Não use `docker compose down -v` a menos que queira apagar o volume inteiro. A rotina da aplicação remove os arquivos MIDI inativos após 24 horas, inclusive os armazenados no volume.

### Acesso pela internet

O BigasHosting está conectado à rede local. Para acessar pelo IP público da conexão residencial, será necessário:

1. Configurar no roteador o encaminhamento TCP das portas escolhidas para o IP LAN do BigasHosting (atualmente `192.168.0.10`, se esse endereço ainda estiver reservado).
2. Liberar as mesmas portas no firewall do Debian e em qualquer firewall do roteador.
3. Verificar se o provedor fornece IPv4 público e não utiliza CGNAT. Sob CGNAT, o encaminhamento convencional de portas não funcionará.

Se o acesso for somente pela rede Tailscale, use o IP Tailscale do BigasHosting nas URLs do arquivo raiz e não abra portas no roteador. O endereço do frontend será `http://IP_TAILSCALE:8081`.

**Atenção:** HTTP sem TLS não criptografa login, tokens ou dados transmitidos. Isso é especialmente importante se a aplicação ficar acessível pela internet pública. Não use redes Wi-Fi públicas para acessar a aplicação nesse modo.

### Limites operacionais

- Mantenha `--workers 1`: os locks de arquivos em uso, os locks de download e o rate limit atual são mantidos em memória pelo processo.
- Não execute mais de uma réplica do backend.
- O volume Docker preserva o diretório entre recriações dos containers, enquanto a rotina da aplicação elimina os arquivos inativos.
- O volume não substitui backup dos dados originais no Supabase.
- O endpoint `/health` verifica somente se a API responde; não testa Supabase, Storage ou SMTP.

### Antes de liberar o acesso

1. Confirme que as migrations de `supabase/migrations/` foram executadas no projeto Supabase, na ordem documentada acima.
2. Confirme que os buckets `Arquivos MIDI` e `Fotos de perfil` existem e têm as políticas esperadas.
3. Confira as portas e o firewall.
4. Teste cadastro, login, recuperação de senha, upload, criação/edição/exclusão de tablaturas, curtidas e reprodução MIDI.
5. Confira os logs dos containers e o espaço em disco.

A configuração do repositório prepara os containers, mas o primeiro deploy depende da configuração de rede do BigasHosting e das credenciais reais do Supabase/SMTP.
