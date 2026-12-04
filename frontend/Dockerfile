# CUCO AI Workforce — frontend (Next.js 15)
# Build context: frontend/.

# ---- build stage ----
FROM node:22-alpine AS builder
WORKDIR /app

# Same-origin API calls in production: leave NEXT_PUBLIC_API_URL empty so the
# browser requests /api/v1/* and Next.js rewrites them to BACKEND_URL.
ARG NEXT_PUBLIC_API_URL=""
ARG NEXT_PUBLIC_APP_MODULES=all
ARG BACKEND_URL=""
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL
ENV NEXT_PUBLIC_APP_MODULES=$NEXT_PUBLIC_APP_MODULES
ENV BACKEND_URL=$BACKEND_URL

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

# ---- runtime stage ----
FROM node:22-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production

COPY --from=builder /app/.next ./.next
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/package.json ./package.json
COPY --from=builder /app/next.config.ts ./next.config.ts

EXPOSE 3000

CMD ["npm", "run", "start"]
