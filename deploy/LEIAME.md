# Colocar o Fluxo no ar (VPS)

O resultado é o Fluxo em `https://fluxo.seudominio.com.br`, com HTTPS automático e uma cópia do banco por dia. É esse endereço que o app Android vai abrir.

O que roda no servidor (tudo com Docker):

| Serviço | O que faz |
|---|---|
| `app` | API + telas, num container só. Roda as migrations ao subir. O banco SQLite fica no volume `dados`. |
| `caddy` | Recebe o tráfego nas portas 80/443, emite e renova o certificado HTTPS e repassa para o `app`. |
| `backup` | Uma vez por dia, copia o banco para `/dados/backups` e apaga cópias com mais de 30 dias. |

## 1. Domínio

Registre um domínio, por exemplo no [Registro.br](https://registro.br) (um `.com.br` custa cerca de R$ 40 por ano). Pode ser o domínio inteiro ou um subdomínio dele (`fluxo.seudominio.com.br`).

## 2. Servidor

Qualquer VPS com Ubuntu 24.04 serve. O Fluxo é leve: 1 vCPU e 1 GB de RAM sobram (ex.: Hetzner CX22, DigitalOcean básico, Contabo, ou o nível gratuito da Oracle Cloud).

Na hora de criar, cadastre sua chave SSH em vez de senha.

## 3. DNS

No painel do domínio, crie um registro **A** com o nome escolhido (ex.: `fluxo`) apontando para o IP do servidor. Pode levar alguns minutos para valer; confira com:

```bash
dig +short fluxo.seudominio.com.br   # tem que mostrar o IP do servidor
```

## 4. Preparar o servidor

```bash
ssh root@IP_DO_SERVIDOR

# Atualizações e firewall: só SSH, HTTP e HTTPS
apt update && apt upgrade -y
ufw allow OpenSSH && ufw allow 80/tcp && ufw allow 443 && ufw --force enable

# Docker
curl -fsSL https://get.docker.com | sh
```

## 5. Subir o Fluxo

```bash
git clone https://github.com/Lulizza/gerenciador-financeiro.git fluxo
cd fluxo/deploy
cp .env.example .env
nano .env                      # troque pelo seu domínio
docker compose up -d --build   # a primeira vez leva alguns minutos
docker compose ps              # app, caddy e backup "running"
```

Se o repositório for privado, o `git clone` vai pedir login: use um [token de acesso](https://github.com/settings/tokens) no lugar da senha, ou uma deploy key.

## 6. Criar o lar e as pessoas

Não há cadastro aberto no app: as contas são criadas por aqui.

```bash
docker compose exec app python -m app.cli criar-lar "Casa"
docker compose exec app python -m app.cli criar-usuario --lar 1 --email voce@exemplo.com --nome Você
docker compose exec app python -m app.cli listar
```

O `criar-usuario` pede a senha duas vezes (pelo menos 12 caracteres). Abra `https://fluxo.seudominio.com.br` e entre.

## Atualizar para uma versão nova

```bash
cd ~/fluxo && git pull
cd deploy && docker compose up -d --build
```

As migrations do banco rodam sozinhas quando o `app` reinicia.

## Backups

Os backups diários ficam no próprio servidor, o que protege contra erro e arquivo corrompido, mas não contra perder o servidor. De vez em quando, copie para o seu computador:

```bash
# no servidor: copia o backup mais recente para fora do volume
docker compose cp backup:/dados/backups ./backups

# no seu computador
scp -r root@IP_DO_SERVIDOR:~/fluxo/deploy/backups ./backups-fluxo
```

Para restaurar um backup, pare o app, troque o arquivo e suba de novo:

```bash
docker compose stop app backup
docker compose cp ./backups/fluxo-2026-11-30.db app:/dados/fluxo.db
docker compose start app backup
```

## Problemas comuns

- **O site não abre ou o certificado falha:** o DNS ainda não aponta para o servidor, ou as portas 80/443 estão fechadas. Veja `docker compose logs caddy`.
- **"Requisição recusada." ao entrar:** o domínio do `.env` não é o mesmo do endereço aberto no navegador.
- **Ver erros do app:** `docker compose logs app --tail 100`. Os logs nunca têm descrições nem valores de lançamentos, só método, caminho, status e um id; o id aparece também na mensagem de erro que a pessoa vê.
