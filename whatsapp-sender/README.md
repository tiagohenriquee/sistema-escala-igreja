# whatsapp-sender

Envia a **escala aprovada** de cada equipe para o grupo do WhatsApp em **dia e hora fixos**, usando a
**Evolution API** que roda na sua máquina. Substitui o antigo `whatsapp-bot` (Baileys): não tem QR
nem sessão para guardar, porque quem mantém o WhatsApp conectado é a Evolution.

## Como funciona

No horário do `SEND_CRON`, para cada equipe com grupo configurado:

1. Confere se o WhatsApp da instância está conectado na Evolution.
2. Entra na API da escala com o login da equipe.
3. Pega a escala **aprovada e ainda não enviada** da semana atual ou da próxima.
4. Manda o texto (o mesmo da tela "WhatsApp" do painel) para o grupo.
5. Marca a escala como **Enviada** na API, e ela aparece assim no Histórico.

A mesma escala nunca é enviada duas vezes: o status "Enviada" na API e o registro local (`data/sent.json`) impedem isso.

> ⚠️ A Evolution está no seu computador, então **o PC precisa estar ligado** no horário do envio. Se estiver desligado, o envio daquela vez não acontece. Rode `npm run send` depois, se precisar.

## Configurar

```bash
cp .env.example .env
```

1. **Chave da Evolution:** abra http://localhost:8085/manager, copie a API key e coloque em `EVOLUTION_API_KEY`.
2. **Usuários da API:** no painel da escala, em **Usuários**, crie um usuário para o envio em cada equipe (ex.: `bot.midia`) e preencha `MIDIA_USERNAME`/`MIDIA_PASSWORD` e `LOUVOR_*`.
3. **Grupos:**
   ```bash
   npm install
   npm run groups      # lista os grupos com o JID (…@g.us)
   ```
   Copie o JID de cada grupo para `MIDIA_GROUP_JID` / `LOUVOR_GROUP_JID`.
4. **Teste agora:** `npm run send` (ou `npm run send -- louvor`). Só envia se houver escala aprovada pendente.

## Rodar sempre (Docker)

```bash
docker compose up -d --build
docker compose logs -f
```

O container reinicia junto com o Docker Desktop. Para mudar o horário, edite `SEND_CRON` no `.env` e rode
`docker compose up -d` de novo.

## Variáveis

| Variável | Para quê |
|---|---|
| `API_BASE_URL` | API da escala (produção: `https://escala-backend.onrender.com`) |
| `EVOLUTION_URL` | Evolution fora do Docker (padrão `http://localhost:8085`) |
| `EVOLUTION_URL_DOCKER` | Evolution vista de dentro do container (padrão `http://host.docker.internal:8085`) |
| `EVOLUTION_API_KEY` | chave da Evolution |
| `EVOLUTION_INSTANCE` | instância que envia (padrão `ibroca`) |
| `MIDIA_USERNAME` / `MIDIA_PASSWORD` | login da mídia na API |
| `LOUVOR_USERNAME` / `LOUVOR_PASSWORD` | login do louvor na API |
| `MIDIA_GROUP_JID` / `LOUVOR_GROUP_JID` | grupo de cada equipe (vazio = fora do envio) |
| `SEND_CRON` | quando enviar (padrão `0 18 * * 5`, sextas 18h) |
| `TZ` | fuso do agendamento (padrão `America/Sao_Paulo`) |
