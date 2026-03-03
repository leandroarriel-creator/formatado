# Dockerfile – servidor Node.js (Express)
FROM node:20-alpine AS base
WORKDIR /app

# Instala dependências de produção
COPY package.json package-lock.json* ./
RUN npm ci --omit=dev

# Copia o código-fonte
COPY src/ ./src/

EXPOSE 3001
CMD ["node", "src/server.js"]
