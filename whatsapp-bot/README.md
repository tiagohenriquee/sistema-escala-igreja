# WhatsApp Bot — Escala Mídia

Serviço que envia a escala aprovada para o **grupo do WhatsApp** da equipe de mídia,
de forma agendada. Usa a biblioteca [Baileys](https://github.com/WhiskeySockets/Baileys)
(WhatsApp Web, sem navegador).

> ⚠️ **Importante:** é uma automação **não-oficial** do WhatsApp. Use um número
> dedicado da equipe. Há um risco (baixo, mas real) de bloqueio pelo WhatsApp.
> A sessão fica salva em `AUTH_DIR` — em produção isso **precisa** de um volume
> persistente, senão o QR terá que ser reescaneado a cada reinício.

## Como funciona

1. O bot conecta ao WhatsApp (pareado uma vez via QR Code).
2. No horário agendado (`SEND_CRON`), ele busca a **última escala aprovada** no
   backend, gera o texto (mesmo do painel) e posta no grupo (`GROUP_JID`).
3. Guarda o ID da última escala enviada para **não repetir**.

Também expõe um HTTP simples: `GET /health`, `GET /groups`, `POST /send`.

## Rodar localmente

```bash
cd whatsapp-bot
cp .env.example .env      # ajuste API_BASE_URL, ADMIN_*, etc.
npm install

# 1) Parear e descobrir o JID do grupo (escaneie o QR que aparece):
npm run groups
#    copie a linha GROUP_JID=...@g.us do grupo desejado para o .env

# 2) Subir o bot:
npm start
```

Teste o envio manual (última escala aprovada):

```bash
curl -X POST http://localhost:8100/send -H "Content-Type: application/json" -d "{}"
```

## Variáveis de ambiente

| Var | Descrição |
|-----|-----------|
| `API_BASE_URL` | URL do backend da escala |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | credenciais de admin (para o bot autenticar na API) |
| `AUTH_DIR` | pasta da sessão do WhatsApp (volume persistente em produção) |
| `PORT` | porta HTTP do bot (padrão 8100) |
| `INTERNAL_TOKEN` | se definido, exige header `x-internal-token` em `/groups` e `/send` |
| `GROUP_JID` | grupo de destino, ex.: `12036304...@g.us` |
| `SEND_CRON` | agendamento cron; vazio = desligado. Ex.: `0 18 * * 5` (sextas 18h) |
| `TZ` | fuso do agendamento (padrão `America/Sao_Paulo`) |

## Docker

```bash
docker build -t escala-whatsapp-bot .
docker run -it -p 8100:8100 -v escala_wa:/data --env-file .env escala-whatsapp-bot
```

O `-it` na primeira execução é importante para você ver e escanear o QR.
