# Fluxo

Gerenciador financeiro pessoal. Você envia o extrato bancário do mês (OFX ou CSV; PDF previsto na fase 7) e o Fluxo organiza entradas e saídas por categoria, com um resumo gráfico. Cada mês vira uma página própria e os meses anteriores nunca são apagados.

Funciona no navegador do computador e do celular, com os dados guardados no servidor. A instalação como PWA (Android e iPhone) está prevista na fase 6.

> **Status:** em desenvolvimento. Veja o andamento em [Fases](#fases).

## Stack

| Camada | Tecnologias |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Pydantic v2, SQLite (com caminho para PostgreSQL) |
| Leitura de extratos | OFX e CSV (formatos brasileiros); PDF previsto (pdfplumber, best-effort) |
| Frontend | React, Vite, TypeScript, CSS próprio com design tokens (vite-plugin-pwa na fase 6) |
| Testes | pytest e Vitest |

## Estrutura

```
backend/    API, parsers de extrato, categorização e resumo
frontend/   app web (React)
deploy/     Docker Compose, Caddy e guia para colocar no ar
```

## Como rodar o backend

Requer o [uv](https://docs.astral.sh/uv/), que baixa o Python 3.12 sozinho.

```bash
cd backend
cp .env.example .env              # ajuste se precisar
uv sync                           # instala as dependências
uv run alembic upgrade head       # cria o banco (SQLite em backend/fluxo.db)

# Não há cadastro aberto: lar e usuários são criados pela linha de comando.
uv run python -m app.cli criar-lar "Casa"
uv run python -m app.cli criar-usuario --lar 1 --email voce@exemplo.com --nome Você
uv run python -m app.cli listar

uv run uvicorn --factory app.main:create_app --reload --no-access-log
```

A API fica em `http://localhost:8000` e a documentação interativa em `/docs` (só com `FLUXO_AMBIENTE=dev`).

Requisições que alteram dados precisam dos cabeçalhos `Origin` (uma das `FLUXO_ORIGENS_PERMITIDAS`) e `X-Fluxo: 1`:

```bash
curl -c cookies.txt -X POST http://localhost:8000/api/auth/login \
  -H 'Origin: http://localhost:5173' -H 'X-Fluxo: 1' -H 'Content-Type: application/json' \
  -d '{"email": "voce@exemplo.com", "senha": "..."}'
curl -b cookies.txt http://localhost:8000/api/auth/me
```

### Enviar um extrato

Crie uma conta (um apelido como "Nubank") e envie o arquivo OFX ou CSV para ela:

```bash
curl -b cookies.txt -X POST http://localhost:8000/api/contas \
  -H 'Origin: http://localhost:5173' -H 'X-Fluxo: 1' -H 'Content-Type: application/json' \
  -d '{"nome": "Nubank"}'
curl -b cookies.txt -X POST http://localhost:8000/api/importacoes \
  -H 'Origin: http://localhost:5173' -H 'X-Fluxo: 1' \
  -F conta_id=1 -F arquivo=@extrato.ofx
```

- O formato é reconhecido pelo conteúdo. CSV: o cabeçalho é achado pelos nomes das colunas (data, descrição, valor ou crédito/débito), o que cobre Nubank (conta e fatura), Inter, Itaú e layouts parecidos.
- Cada lançamento vai para o mês da própria data; um extrato que atravessa dois meses alimenta os dois.
- Se a conta já tem lançamentos num desses meses, a resposta é **409** com `meses_existentes`. Reenvie com `-F modo=substituir` (troca os lançamentos da conta naqueles meses) ou `-F modo=mesclar` (só acrescenta os que faltam, sem duplicar).
- Limite de 5 MB por arquivo. Em produção, configure o mesmo limite no proxy (ex.: `client_max_body_size 6m` no nginx), para o upload ser cortado antes de chegar à API.

### Categorias

- Cada lançamento importado ganha uma categoria por palavra-chave da descrição (regras padrão do lar, em `backend/app/seed.py`). O que nenhuma regra reconhece vai para "Outros" ou "Outras entradas".
- `PATCH /api/lancamentos/{id}` com `{"categoria_id": N}` corrige a categoria. A correção vira uma regra só de quem corrigiu (a descrição sem os números, então "IFOOD *4521" e "IFOOD *9876" contam como iguais), que vale para os próximos extratos e atualiza os lançamentos iguais já importados. Envie `"criar_regra": false` para corrigir só aquele.
- `GET /api/regras` lista as regras da pessoa e `DELETE /api/regras/{id}` apaga uma.
- Lar criado antes da fase 3? Rode `uv run python -m app.cli regras-padrao --lar 1`.

### Resumo

- `GET /api/meses`: todos os meses, do mais novo ao mais antigo, com saldo, entradas e saídas (lista lateral e botões de mês).
- `GET /api/meses/2026-10`: saldo, totais e quantidades, diferença para o mês anterior, entradas e saídas por categoria (com cor e porcentagem), maior gasto e os meses vizinhos para as setas.
- `GET /api/meses/2026-10/lancamentos?tipo=saida`: lançamentos do mês (`tipo` opcional: `entrada` ou `saida`).

Valores em reais saem como texto (`"1234.56"`) para não perder centavos.

Testes e lint:

```bash
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

## Como rodar o frontend

Requer Node.js 20 ou mais novo. Com o backend rodando na porta 8000:

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173 (o Vite repassa /api para o backend)
npm test           # Vitest
npm run build      # versão de produção em frontend/dist
```

- Abaixo de 768 px de largura aparece o layout de celular, uma tela própria; acima, o de computador.
- As fontes (Inter e Bricolage Grotesque) vêm junto do app, sem depender do Google Fonts.
- `VITE_API_URL` aponta para o servidor quando o app não é servido por ele (app Android). Vazio: mesma origem.

## Colocar no ar

O deploy num VPS (Docker + Caddy com HTTPS automático + backup diário) está em [`deploy/LEIAME.md`](deploy/LEIAME.md). Em produção, a própria API serve as telas compiladas (`FLUXO_PASTA_TELAS`), então site, API e app Android usam um endereço só.

## Fases

- [x] 1. Fundação: monorepo, models, migrations e autenticação
- [x] 2. Importação: upload, parsers OFX/CSV, detecção do mês, substituir ou mesclar
- [x] 3. Categorização: regras por palavra-chave e correções que viram regra
- [x] 4. API de resumo: totais, saldo, comparação com o mês anterior, categorias
- [x] 5. Frontend web: layout de computador, upload com progresso, tema claro/escuro
- [x] 6a. Deploy: Docker, Caddy com HTTPS e backup diário
- [ ] 6. PWA: instalação, Web Share Target (o layout de celular já existe)
- [ ] 7. PDF e acabamento: parser de PDF, estados vazios, acessibilidade

## Fluxo de branches

```
feat/*, fix/*, bugfix/*, hotfix/*  ──PR──▶  dev  ──(release)──▶  main
```

- **main**: protegida, sem push e sem merge direto.
- **dev**: branch padrão. Só recebe merge via pull request de uma branch de trabalho, depois que o check de nome passa.
- **Branches de trabalho**: `tipo/nome-em-kebab-case`, com `tipo` sendo `feat`, `fix`, `bugfix` ou `hotfix`.
  Exemplo: `feat/parser-ofx`, `fix/arredondamento-resumo`.

O GitHub recusa branches com nomes fora desse padrão, e o workflow `nome-da-branch` valida cada pull request para `dev`.

## Segurança

O app lida com dados bancários. Os arquivos enviados não são guardados depois do processamento, toda consulta é filtrada pelo usuário logado, os segredos ficam em `.env` (fora do git) e os logs não registram descrições nem valores.
