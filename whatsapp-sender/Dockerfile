FROM node:20-alpine
WORKDIR /app
ENV NODE_ENV=production
COPY package.json package-lock.json ./
RUN npm ci --omit=dev
COPY src ./src
# Registro das escalas enviadas (montado como volume)
RUN mkdir -p /app/data && chown -R node:node /app
USER node
ENV STATE_DIR=/app/data
CMD ["node", "src/index.js"]
