# WhatsApp Bot — Escala

Serviço que envia a escala aprovada para o **grupo do WhatsApp** de cada equipe
(**mídia** e **louvor**), de forma agendada. Usa a biblioteca
[Baileys](https://github.com/WhiskeySockets/Baileys) (WhatsApp Web, sem navegador).

> ⚠️ **Importante:** é uma automação **não-oficial** do WhatsApp. Use um número
> dedicado da equipe. Há um risco (baixo, mas real) de bloqueio pelo WhatsApp.
> A sessão fica salva em `AUTH_DIR` — em produção isso **precisa** de um volume
> persistente, senão o QR terá que ser reescaneado a cada reinício.

## Como funciona

1. O bot conecta ao WhatsApp (pareado uma vez via QR Code).
2. No horário agendado (`SEND_CRON`), para **cada equipe com grupo configurado**
   ele busca a **última escala aprovada** no backend, gera o texto (mesmo do
   painel) e posta no grupo daquela equipe (`GROUP_JID` / `LOUVOR_GROUP_JID`).
3. Guarda o ID da última escala enviada **por equipe**, para não repetir.

Também expõe um HTTP simples: `GET /health`, `GET /groups`, `POST /send`.

## Rodar localmente

```bash
cd whatsapp-bot
cp .env.example .env      # ajuste API_BASE_URL, ADMIN_*, etc.
npm install

# 1) Parear e descobrir o JID dos grupos (escaneie o QR que aparece):
npm run groups
#    copie o ...@g.us do grupo da mídia para GROUP_JID
#    e o do grupo do louvor para LOUVOR_GROUP_JID

# 2) Subir o bot:
npm start
```

Teste o envio manual (última escala aprovada da mídia):

```bash
curl -X POST http://localhost:8100/send -H "Content-Type: application/json" -d "{}"
```

E a do louvor:

```bash
curl -X POST http://localhost:8100/send -H "Content-Type: application/json" -d "{\"ministry\":\"louvor\"}"
```

## Variáveis de ambiente

| Var | Descrição |
|-----|-----------|
| `API_BASE_URL` | URL do backend da escala |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | um usuário da **mídia** na API |
| `LOUVOR_USERNAME` / `LOUVOR_PASSWORD` | um usuário do **louvor** na API |

> **Recomendado:** crie no painel (**Usuários**) um usuário só para o bot em cada equipe, por exemplo `bot.midia`. Assim, quando um responsável trocar a própria senha, o bot continua funcionando.
| `AUTH_DIR` | pasta da sessão do WhatsApp (volume persistente em produção) |
| `PORT` | porta HTTP do bot (padrão 8100) |
| `INTERNAL_TOKEN` | se definido, exige header `x-internal-token` em `/groups` e `/send` |
| `GROUP_JID` | grupo da mídia, ex.: `12036304...@g.us` |
| `LOUVOR_GROUP_JID` | grupo do louvor (vazio = louvor fica fora do envio agendado) |
| `SEND_CRON` | agendamento cron; vazio = desligado. Ex.: `0 18 * * 5` (sextas 18h) |
| `TZ` | fuso do agendamento (padrão `America/Sao_Paulo`) |

## Docker

```bash
docker build -t escala-whatsapp-bot .
docker run -it -p 8100:8100 -v escala_wa:/data --env-file .env escala-whatsapp-bot
```

O `-it` na primeira execução é importante para você ver e escanear o QR.
