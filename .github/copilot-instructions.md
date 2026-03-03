## Formatador para Anki — Status do Projeto

- [x] Verificar arquivo copilot-instructions.md
- [x] Requisitos esclarecidos: React + Vite (client) / Node.js + Express (server)
- [x] Scaffold concluído: `/client` com Vite+React, `/server` com Express
- [x] Backend implementado: `POST /api/generate-csv` com modos automático/manual, tags, delimitador, sanitização e logs
- [x] Frontend implementado: textarea, seleção de modo/delimitador/tag, preview, download, spinner
- [x] Docker configurado: `Dockerfile` (server), `Dockerfile` (client), `docker-compose.yml`
- [x] Documentação: `README.md` completo com uso local, Docker, deploy, API e guia de importação no Anki
- [x] Verificações: dependências instaladas, build sem erros

## Regras do projeto
- Backend: Node.js + Express, `type: "module"`, porta 3001
- Frontend: React 19 + Vite 7, porta 5173, proxy `/api` → `localhost:3001`
- Delimitador padrão: ponto e vírgula (`;`)
- Codificação: UTF-8 com BOM
- Sem dependências externas de processamento de texto — lógica própria no controller
- Variáveis de ambiente via `.env` / `.env.example`

