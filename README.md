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

Copie `backend/.env.example` para `backend/.env` e **altere as senhas das duas contas (`ADMIN_PASSWORD`, `LOUVOR_PASSWORD`) e o `JWT_SECRET`** antes de subir em produção. A API exige login (JWT) em todos os endpoints de dados, e o token carrega a equipe que define o escopo dos dados.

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
