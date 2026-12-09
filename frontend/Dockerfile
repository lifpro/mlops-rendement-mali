# Interface web Next.js : installation + build + démarrage
#   docker compose up -d --build frontend     -> http://localhost:3001

# 1. Installation des dépendances (couche mise en cache tant que package.json ne change pas)
FROM node:22-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json* ./
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

# 2. Build de production
FROM node:22-alpine AS build
WORKDIR /app
# Adresse de l'API vue depuis le conteneur (nom du service Compose).
# Next.js fige les réécritures au build : changer cette valeur impose un nouveau build.
ARG API_URL=http://api:8000
ENV API_URL=$API_URL NEXT_TELEMETRY_DISABLED=1
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

# 3. Image d'exécution
FROM node:22-alpine
WORKDIR /app
ARG API_URL=http://api:8000
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 API_URL=$API_URL
COPY --from=build --chown=node:node /app/package.json /app/next.config.ts ./
COPY --from=build --chown=node:node /app/node_modules ./node_modules
COPY --from=build --chown=node:node /app/public ./public
COPY --from=build --chown=node:node /app/.next ./.next
USER node
EXPOSE 3001
CMD ["npm", "start"]
