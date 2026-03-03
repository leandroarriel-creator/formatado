# 🃏 Formatador para Anki

Aplicação web full-stack que transforma texto bruto em arquivos `.csv` compatíveis com o **Anki** para criação de flashcards.

---

## 📁 Estrutura do projeto

```
Formatador/
├── client/          # React + Vite (frontend)
├── server/          # Node.js + Express (API)
├── docker-compose.yml
└── .gitignore
```

---

## ⚡ Rodar localmente

### Pré-requisitos
- Node.js 18+
- npm 9+

### 1. Instalar dependências

```bash
# Backend
cd server
npm install

# Frontend
cd ../client
npm install
```

### 2. Configurar variáveis de ambiente

```bash
# Backend
cp server/.env.example server/.env

# Frontend (opcional em dev — proxy do Vite já redireciona)
cp client/.env.example client/.env
```

### 3. Iniciar os servidores

**Terminal 1 — Backend:**
```bash
cd server
npm run dev
# Rodando em http://localhost:3001
```

**Terminal 2 — Frontend:**
```bash
cd client
npm run dev
# Acessível em http://localhost:5173
```

---

## 🐳 Rodar com Docker

```bash
docker-compose up --build
```

- Frontend: `http://localhost`
- Backend: `http://localhost:3001`

---

## ☁️ Deploy em produção (acesso via web)

A stack usa **Render** para o backend e **Vercel** para o frontend — ambos gratuitos para projetos pessoais.

### Visão geral do fluxo

```
GitHub repo
  ├── /server  →  Render Web Service  (https://anki-csv-server.onrender.com)
  └── /client  →  Vercel              (https://meuapp.vercel.app)
```

---

### Passo 1 — Publicar o código no GitHub

```bash
cd /caminho/para/Formatador
git init
git add .
git commit -m "feat: initial commit"
# Crie um repositório no GitHub e conecte:
git remote add origin https://github.com/SEU_USUARIO/SEU_REPO.git
git push -u origin main
```

---

### Passo 2 — Deploy do Backend no Render

1. Acesse [render.com](https://render.com) e faça login com GitHub.
2. Clique em **New → Web Service**.
3. Selecione o repositório.
4. Configure:

   | Campo | Valor |
   |-------|-------|
   | **Root Directory** | `server` |
   | **Runtime** | `Node` |
   | **Build Command** | `npm install` |
   | **Start Command** | `node src/server.js` |

5. Em **Environment Variables**, adicione:

   | Variável | Valor |
   |----------|-------|
   | `NODE_ENV` | `production` |
   | `CLIENT_ORIGIN` | *(deixe vazio por ora — preencha após o Passo 3)* |

6. Clique em **Create Web Service**.
7. Aguarde o deploy. Anote a URL gerada, ex: `https://anki-csv-server.onrender.com`.
8. Teste: `https://anki-csv-server.onrender.com/health` deve retornar `{"status":"ok"}`.

---

### Passo 3 — Deploy do Frontend no Vercel

1. Acesse [vercel.com](https://vercel.com) e faça login com GitHub.
2. Clique em **Add New → Project**.
3. Selecione o repositório.
4. Configure:

   | Campo | Valor |
   |-------|-------|
   | **Root Directory** | `client` |
   | **Framework Preset** | `Vite` |
   | **Build Command** | `npm run build` |
   | **Output Directory** | `dist` |

5. Em **Environment Variables**, adicione:

   | Variável | Valor |
   |----------|-------|
   | `VITE_API_URL` | `https://anki-csv-server.onrender.com` *(URL do Passo 2)* |

6. Clique em **Deploy**.
7. Anote a URL gerada, ex: `https://meuapp.vercel.app`.

---

### Passo 4 — Conectar backend ↔ frontend (CORS)

De volta ao Render:

1. Vá em **Environment → Edit Variables**.
2. Adicione/atualize:

   | Variável | Valor |
   |----------|-------|
   | `CLIENT_ORIGIN` | `https://meuapp.vercel.app` *(URL do Passo 3)* |

3. O Render fará redeploy automático.

> **Domínio customizado?** Se tiver `www.meudominio.com` + `api.meudominio.com`,
> separe as origens por vírgula: `CLIENT_ORIGIN=https://meudominio.com,https://www.meudominio.com`

---

### Alternativa: Deploy com Blueprint (render.yaml)

O arquivo `render.yaml` na raiz já configura o backend automaticamente:

1. No Render: **New → Blueprint**.
2. Selecione o repositório.
3. O Render lê o `render.yaml` e cria o serviço.
4. Após o deploy, defina `CLIENT_ORIGIN` nas variáveis de ambiente.

---

### Resumo das URLs após o deploy

| Serviço | URL |
|---------|-----|
| Frontend (Vercel) | `https://meuapp.vercel.app` |
| Backend /health | `https://anki-csv-server.onrender.com/health` |
| API endpoint | `https://anki-csv-server.onrender.com/api/generate-csv` |

> ⚠️ **Plano gratuito do Render:** o serviço "hiberna" após 15 min sem requisições.
> A primeira requisição pode demorar ~30s para "acordar". Para evitar isso, use o
> plano pago ou configure um cron de ping (ex: UptimeRobot).

---

## 🔌 API

### `POST /api/generate-csv`

**Body JSON:**
```json
{
  "text": "Pergunta: O que é osmose?\nResposta: Difusão de água.",
  "mode": "automatic",
  "delimiter": ";",
  "tag": "Biologia::Célula"
}
```

| Campo       | Tipo   | Padrão     | Descrição |
|-------------|--------|------------|-----------|
| `text`      | string | —          | Texto bruto (obrigatório) |
| `mode`      | string | `"manual"` | `"automatic"` ou `"manual"` |
| `delimiter` | string | `";"`      | `";"` ou `","` |
| `tag`       | string | `""`       | Tag do Anki (opcional) |

**Resposta:** arquivo `flashcards.csv` (Content-Disposition: attachment), codificado em UTF-8 com BOM.

### `GET /health`
Retorna `{ "status": "ok" }`.

---

## 🃏 Modos de processamento

### Automático
Detecta pares de pergunta/resposta no texto. Aceita variações:
- `Pergunta:` / `Resposta:`
- `P:` / `R:`
- `Question:` / `Answer:`
- `Front:` / `Back:`

**Exemplo de entrada:**
```
Pergunta: Qual a capital do Brasil?
Resposta: Brasília

Pergunta: O que é DNA?
Resposta: Ácido desoxirribonucleico, portador da informação genética.
```

### Manual
Cada parágrafo (separado por linha em branco) vira a **frente** do flashcard. O **verso** fica vazio para você preencher no Anki.

---

## 📥 Como importar no Anki

1. Abra o Anki → **Arquivo → Importar**.
2. Selecione o arquivo `flashcards.csv`.
3. Configure:
   - **Tipo de nota:** Básico
   - **Separador de campo:** Ponto e vírgula (`;`) ou Vírgula (`,`) — conforme o escolhido
   - **Codificação:** UTF-8
   - Marque **"Permitir HTML nos campos"** se necessário
4. Se usou tags, mapeie a coluna 3 para o campo **Tags**.
5. Clique em **Importar**.

---

## 🛠️ Scripts disponíveis

| Diretório | Comando | Ação |
|-----------|---------|------|
| `server`  | `npm run dev` | Inicia com hot-reload (`--watch`) |
| `server`  | `npm start` | Inicia em produção |
| `client`  | `npm run dev` | Vite dev server |
| `client`  | `npm run build` | Build de produção |
| `client`  | `npm run preview` | Preview do build |

---

## 🔒 Segurança e boas práticas

- Entrada limitada a 2 MB por requisição.
- Campos sanitizados (aspas e quebras de linha tratados via RFC 4180).
- CORS restrito via variável `CLIENT_ORIGIN`.
- Logs com Morgan (nível `dev`).
- Erros internos não expõem stack trace ao cliente.
