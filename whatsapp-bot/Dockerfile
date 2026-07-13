FROM node:22-alpine

WORKDIR /app

# Instala só as dependências primeiro (cache de build)
COPY package.json ./
RUN npm install --omit=dev

COPY src ./src

# Sessão do WhatsApp: monte um volume persistente aqui.
ENV AUTH_DIR=/data/auth
VOLUME ["/data"]

# Usuário não-root
RUN addgroup -S app && adduser -S app -G app && mkdir -p /data && chown -R app:app /data /app
USER app

EXPOSE 8100
CMD ["node", "src/index.js"]
