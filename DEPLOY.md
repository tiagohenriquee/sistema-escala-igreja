# 🚀 Como publicar o sistema de graça (passo a passo)

Este guia é para quem **nunca fez deploy**. Vamos colocar o sistema no ar usando 3 serviços gratuitos:

| Parte | Serviço | O que faz |
|---|---|---|
| 🗄️ Banco de dados | **Neon** | Guarda os dados (Postgres grátis) |
| ⚙️ Backend (API) | **Render** | Roda o FastAPI (a "cozinha" do sistema) |
| 🎨 Frontend (tela) | **Vercel** | Mostra a interface React pro usuário |

> ⏱️ Tempo estimado: 30–40 minutos. Você vai criar 3 contas gratuitas (pode usar login com GitHub/Google nas três).

A ordem importa! Faça **Neon → Render → Vercel → ajuste final**. Por quê? O frontend precisa saber o endereço do backend, e o backend precisa saber o endereço do frontend. Seguindo essa ordem, a gente encaixa tudo certinho.

---

## ✅ Passo 0 — Colocar o código no GitHub

Os três serviços publicam a partir de um repositório no GitHub. Se o seu código ainda não está lá:

1. Crie uma conta em https://github.com (se ainda não tiver).
2. Crie um repositório novo (botão **New**), por exemplo `escala-midia`. Deixe **vazio** (sem README).
3. No terminal, dentro da pasta do projeto (`D:\Midia`), rode:

```bash
git add .
git commit -m "Preparar para deploy"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/escala-midia.git
git push -u origin main
```

> Troque `SEU_USUARIO` pelo seu usuário do GitHub. Se pedir login, use seu usuário e um **token** (GitHub não aceita mais senha) — crie em https://github.com/settings/tokens.

✔️ **Resultado:** seu código aparece no GitHub. Agora os serviços conseguem enxergá-lo.

---

## 🗄️ Passo 1 — Banco de dados no Neon

1. Acesse https://neonno neopn .tech e clique em **Sign up** (pode entrar com o GitHub).
2. Crie um projeto (**Create project**). Dê um nome, ex.: `escala`. Pode deixar a região padrão.
3. Assim que criar, o Neon mostra uma **Connection string**. Vai ser algo assim:

   ```
   postgresql://usuario:senha@ep-xxxx.sa-east-1.aws.neon.tech/escala?sslmode=require
   ```

4. **Copie** essa string e guarde no bloco de notas. Você vai **trocar uma parte dela**:
   - Onde está `postgresql://` → troque por **`postgresql+psycopg://`**
   - O resto fica igual (incluindo o `?sslmode=require` no final).

   Ficará assim:
   ```
   postgresql+psycopg://usuario:senha@ep-xxxx.sa-east-1.aws.neon.tech/escala?sslmode=require
   ```

✔️ **Resultado:** você tem a `DATABASE_URL` pronta. Guarde-a — vamos usar no Render.

---

## ⚙️ Passo 2 — Backend no Render

1. Acesse https://render.com e clique em **Get Started** (entre com o GitHub).
2. No painel, clique em **New +** → **Blueprint**.
3. Conecte seu repositório `escala-midia`. O Render vai **ler o arquivo `render.yaml`** que já está no projeto e propor criar o serviço `escala-backend`.
4. Ele vai pedir alguns valores (porque são segredos). Preencha:

   | Campo | O que colocar |
   |---|---|
   | `DATABASE_URL` | a string do Neon do Passo 1 (com `postgresql+psycopg://`) |
   | `ADMIN_PASSWORD` | senha do **responsável pela mídia** |
   | `LOUVOR_PASSWORD` | senha do **responsável pelo louvor** (use uma senha diferente) |
   | `CORS_ORIGINS` | deixe **temporariamente** assim: `["http://localhost:5173"]` (ajustamos no Passo 4) |

   > `JWT_SECRET` o Render gera sozinho. Os usuários já vêm prontos:
   > `ADMIN_USERNAME=admin` (mídia) e `LOUVOR_USERNAME=louvor` (louvor).

5. Clique em **Apply** / **Create**. O Render vai construir e subir o backend (demora alguns minutos na primeira vez).
6. Quando terminar, no topo da página do serviço aparece a URL pública, algo como:
   ```
   https://escala-backend.onrender.com
   ```
7. Teste: abra `https://escala-backend.onrender.com/health` no navegador. Tem que aparecer `{"status":"ok"}`.

> 💤 **Importante:** no plano grátis, o backend "dorme" depois de ~15 min sem uso. No primeiro acesso depois disso, ele demora ~30–50s pra "acordar". É normal.

✔️ **Resultado:** backend no ar. Guarde a URL (`https://escala-backend.onrender.com`).

---

## 🎨 Passo 3 — Frontend na Vercel

1. Acesse https://vercel.com e clique em **Sign Up** (entre com o GitHub).
2. No painel, clique em **Add New...** → **Project**.
3. Encontre o repositório `escala-midia` e clique em **Import**.
4. Agora a parte mais importante da configuração:
   - **Root Directory:** clique em **Edit** e selecione a pasta **`frontend`**. (Isso diz pra Vercel que o site está dentro dessa subpasta.)
   - **Framework Preset:** ela deve detectar **Vite** sozinha. Se não, selecione Vite.
   - **Build Command** e **Output Directory:** deixe o padrão (`npm run build` e `dist`).
5. Abra a seção **Environment Variables** e adicione uma:
   - **Name:** `VITE_API_BASE_URL`
   - **Value:** a URL do backend do Render, **sem barra no final**, ex.: `https://escala-backend.onrender.com`
6. Clique em **Deploy**. Em ~1 minuto ela publica.
7. A Vercel mostra a URL do seu site, algo como:
   ```
   https://escala-midia.vercel.app
   ```

✔️ **Resultado:** o site está no ar! Mas ainda não vai logar — falta liberar a conversa entre frontend e backend. É o próximo passo.

---

## 🔗 Passo 4 — Ligar os dois (CORS)

Por segurança, o backend só aceita pedidos de endereços que você autorizar. Vamos autorizar a URL da Vercel.

1. Volte ao **Render** → seu serviço `escala-backend` → aba **Environment**.
2. Edite a variável **`CORS_ORIGINS`** e coloque a URL da Vercel **dentro de colchetes e aspas, sem barra no final**:
   ```
   ["https://escala-midia.vercel.app"]
   ```
   > ⚠️ Tem que ser exatamente esse formato (é uma lista JSON). Use a **sua** URL real da Vercel.
3. Salve. O Render reinicia o backend sozinho (aguarde ~1 min).

✔️ **Resultado:** frontend e backend conversando.

---

## 🎉 Passo 5 — Testar

1. Abra a URL da Vercel (`https://escala-midia.vercel.app`).
2. Vai cair na tela de **login**.
3. Entre com uma das duas contas:

   | Equipe | Usuário | Senha |
   |---|---|---|
   | Mídia | `admin` | a de `ADMIN_PASSWORD` (Passo 2) |
   | Louvor | `louvor` | a de `LOUVOR_PASSWORD` (Passo 2) |

   > Cada conta enxerga **apenas** os seus integrantes, funções, dias e escalas.
   > As funções já vêm criadas: mídia (Sonoplasta, Storymaker, Fotos, Videomaker)
   > e louvor (Baterista, Guitarrista, Tecladista, Baixista, Violão, Backing Vocal,
   > Vocalista). Dá para editar tudo depois nas telas **Funções** e **Dias da Escala**.

> Se der erro no primeiro clique, pode ser o backend "acordando" (passo 2, aviso do soninho). Espere ~30s e tente de novo.

Pronto — está no ar e de graça! 🥳

---

## 🔄 Como atualizar depois

Sempre que você mudar o código e der `git push`, **Render e Vercel publicam automaticamente** a nova versão. Não precisa repetir nada deste guia.

## ⏰ API sempre acordada (opcional, já vem ligado)

O workflow `.github/workflows/keep-alive.yml` chama a API a cada 10 minutos das 07h às 23h (horário de Brasília). Assim ela não "dorme" no horário de uso e ninguém espera o carregamento. De madrugada ela dorme normalmente: são cerca de 500 h por mês, dentro das 750 h grátis do Render.

- O endereço padrão é `https://escala-backend-0ql1.onrender.com`. Se mudar, crie a variável **API_URL** em GitHub → Settings → Secrets and variables → Actions → **Variables**.
- O GitHub pode atrasar alguns minutos os agendamentos. Ele também **pausa agendamentos de repositórios sem nenhum commit por 60 dias**: se isso acontecer, reative em **Actions → Manter a API acordada → Enable workflow**.

## 💾 Backup do banco

O workflow `.github/workflows/backup.yml` faz um backup **toda segunda às 06h** e guarda por 90 dias, em **Actions → Backup do banco → (execução) → Artifacts**. Antes de ser guardado, o arquivo é **criptografado**, porque artefatos de repositório público podem ser baixados por qualquer pessoa logada no GitHub.

**Ativar (uma vez):** em GitHub → Settings → Secrets and variables → Actions → **Secrets**, crie:

| Secret | Valor |
|---|---|
| `BACKUP_DATABASE_URL` | O mesmo `DATABASE_URL` do Render (pode ser com `postgresql+psycopg://`) |
| `BACKUP_PASSPHRASE` | Uma senha longa só para os backups. **Guarde num lugar seguro**: sem ela o backup não abre |

Depois rode uma vez à mão (**Actions → Backup do banco → Run workflow**) para conferir.

**Restaurar** (precisa de Docker e do `gpg`, que vem com o Git for Windows):

```bash
# 1. Baixe o .zip do artifact, extraia, e descriptografe (pede a BACKUP_PASSPHRASE):
gpg -d -o escala.dump escala-AAAA-MM-DD.dump.gpg

# 2. Restaure num banco VAZIO (crie um novo no Neon, ou um branch):
docker run --rm -v "$PWD:/b" postgres:18-alpine   pg_restore --no-owner --no-privileges -d "postgresql://USUARIO:SENHA@HOST/BANCO?sslmode=require" /b/escala.dump
```

Se o banco de destino for Postgres 16 ou anterior, pode aparecer `unrecognized configuration parameter "transaction_timeout"`. Pode ignorar, o restante é restaurado normalmente. Depois, aponte o `DATABASE_URL` do Render para o banco restaurado.

## ❓ Problemas comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| Login dá erro de "rede"/CORS | `CORS_ORIGINS` errado | Confira o formato `["https://...vercel.app"]`, sem barra final, com a URL exata |
| Primeira chamada muito lenta | Backend dormindo (plano free) | O site mostra a tela "Preparando o sistema" e entra sozinho. Se acontecer no horário de uso, confira se o workflow **Manter a API acordada** está ativo |
| Integrante diz que o link "não abre" | Link trocado/desativado, ou integrante inativo | Em **Integrantes → ⋯ → Link de disponibilidade**, gere um novo e reenvie |
| `/health` não responde | Backend não subiu | Veja os **Logs** no Render; cheque se a `DATABASE_URL` tem `postgresql+psycopg://` |
| Página em branco / 404 ao recarregar | Falta o `vercel.json` | Ele já está no projeto; confirme que o **Root Directory** na Vercel é `frontend` |
| Não loga, senha "errada" | No **primeiro** deploy: `ADMIN_PASSWORD` / `LOUVOR_PASSWORD` diferente. Depois: a senha foi trocada no painel | As variáveis só criam o primeiro usuário. Depois disso, peça a outro responsável para redefinir sua senha em **Usuários** |
| "Muitas tentativas de login" | 5 senhas erradas seguidas | Aguarde 15 minutos |
| Render não sobe: "Configuração de autenticação insegura" / "Defina uma senha real" | `JWT_SECRET` ou senha inicial no padrão `change-me` | Defina valores reais nas variáveis do Render |
| Louvor vê os dados da mídia | login feito com a conta errada | Saia e entre com o usuário `louvor` |
