#!/usr/bin/env bash
set -euo pipefail

export DATABASE_URL="${DATABASE_URL:-postgresql://lucky:lucky@localhost:5432/lucky_draw}"
export SECRET_KEY="${SECRET_KEY:-sbom-test-secret}"
export PORT="${PORT:-3000}"

echo "Installing dependencies..."
npm install

echo "Generating Prisma client..."
npx prisma generate

echo "Pushing schema (dev)..."
npx prisma db push || true

echo "Starting Node.js API on http://0.0.0.0:${PORT}"
node src/api/server.js
