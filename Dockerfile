# Docker image of the Campus Notice Board web server.
FROM node:22-alpine

ENV NODE_ENV=production \
    PORT=3000
WORKDIR /app

# Install dependencies first so this layer is cached between builds.
COPY package.json package-lock.json ./
RUN npm ci --omit=dev --no-audit --no-fund && npm cache clean --force

COPY src/ ./src/
COPY public/ ./public/

USER node
EXPOSE 3000
CMD ["node", "--expose-gc", "src/server.js"]
