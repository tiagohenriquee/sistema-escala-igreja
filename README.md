# Escala

Sistema de escala semanal para as equipes da igreja. Gera escalas automaticamente, permite edição manual e preview WhatsApp para copiar.

Atende duas equipes, cada uma com o seu login e os seus dados isolados:

| Equipe | Usuário | Funções que já vêm criadas |
|---|---|---|
| Mídia | `admin` (`ADMIN_*`) | Sonoplasta, Storymaker, Fotos, Videomaker |
| Louvor | `louvor` (`LOUVOR_*`) | Baterista, Guitarrista, Tecladista, Baixista, Violão, Backing Vocal, Vocalista |

Integrantes, funções, dias, disponibilidades e escalas de uma equipe nunca aparecem para a outra.

## Stack
- FastAPI + SQLAlchemy + PostgreSQL + Alembic
- React + Vite + TypeScript
- Docker

## Configuração

Copie `backend/.env.example` para `backend/.env` e **defina `ADMIN_PASSWORD`, `LOUVOR_PASSWORD` e o `JWT_SECRET`** antes de subir em produção. A API exige login (JWT) em todos os endpoints de dados, e o token carrega a equipe que define o escopo dos dados.

### Usuários

Cada responsável tem o seu próprio login (tabela `users`, senha guardada só em hash scrypt).

- **Primeiro acesso:** na primeira subida, o seed cria um usuário por equipe com `ADMIN_USERNAME`/`ADMIN_PASSWORD` (mídia) e `LOUVOR_USERNAME`/`LOUVOR_PASSWORD` (louvor).
- **Depois disso essas variáveis são ignoradas.** Novos usuários, troca de senha, redefinição e desativação são feitos no painel, em **Usuários**. Mudar a senha no Render não altera mais o login.
- Trocar a senha, desativar alguém ou usar "Sair de todos os dispositivos" encerra as sessões abertas daquele usuário.
- O histórico mostra quem gerou, editou e aprovou cada escala.
- Depois de 5 senhas erradas seguidas, o login daquele usuário fica bloqueado por 15 minutos.

### Link de disponibilidade (para os integrantes)

Em **Integrantes → ⋯ → Link de disponibilidade**, gere um link pessoal e envie pelo botão **Enviar pelo WhatsApp**. O integrante abre no celular, marca os dias em que pode servir e salva, sem login. O resultado aparece na tela **Disponibilidade** e vale para a geração da escala.

- O link é aleatório e só mostra o nome da pessoa e os dias da equipe. Mesmo assim, quem tiver o link consegue alterar a disponibilidade dela, então envie só para a própria pessoa.
- **Gerar novo link** invalida o anterior. **Desativar link** corta o acesso. Integrante inativo não consegue abrir.
- O card do integrante mostra quando ele atualizou pela última vez.

**Pedir para todos de uma vez:** em **Integrantes → Pedir disponibilidade** aparece a lista da equipe com a situação de cada um (Não enviado, Aguardando, Respondeu). **Gerar links que faltam** cria o link de quem ainda não tem, e o botão de cada linha abre o WhatsApp com a mensagem pronta e registra o envio. Quem salvar pelo link depois do envio passa a "Respondeu"; na semana seguinte, é só usar **Pedir de novo**. A tela **Gerar Escala** avisa quem ainda não respondeu.

## Quickstart (Docker)
```bash
docker compose up --build -d
```
O backend aplica as migrations e popula os dados base automaticamente no boot.

Acessos:
- Frontend: http://localhost:5173
- API: http://localhost:8000
- Adminer (console do DB, somente dev): `docker compose --profile dev up -d adminer` → http://localhost:8080

## Deploy gratuito (Vercel + Render + Neon)
Passo a passo completo em [DEPLOY.md](DEPLOY.md).

## Local (sem Docker)

### Backend
```bash
cd backend
python -m venv .venv
# Windows
.\.venv\Scripts\activate
# Linux/macOS
# source .venv/bin/activate

pip install -r requirements.txt

# Configure .env (use backend/.env.example)
alembic upgrade head
python -m app.db.seed
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
# Configure .env (use frontend/.env.example)
npm run dev
```

## Envio automático para o WhatsApp

A pasta [`whatsapp-sender/`](whatsapp-sender/README.md) envia a escala aprovada de cada equipe para o grupo do WhatsApp em dia e hora fixos (padrão: sextas às 18h), usando a **Evolution API**. Depois do envio, a escala fica marcada como **Enviada** no painel (rota `POST /schedules/{id}/mark-sent`). Ele roda em Docker na mesma máquina da Evolution, e essa máquina precisa estar ligada no horário do envio.
