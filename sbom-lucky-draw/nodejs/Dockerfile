FROM node:20-slim AS builder

WORKDIR /app

# Native build deps for bcrypt / sharp
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 make g++ \
    && rm -rf /var/lib/apt/lists/*

COPY package.json package-lock.json* ./
RUN npm install --omit=dev

COPY prisma ./prisma
RUN npx prisma generate

FROM node:20-slim

WORKDIR /app

# Runtime for sharp / bcrypt
RUN apt-get update && apt-get install -y --no-install-recommends \
    libvips42 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/package.json ./
COPY prisma ./prisma
COPY src ./src

ENV NODE_ENV=production
EXPOSE 3000

CMD ["node", "src/api/server.js"]
