# ---- build stage: install production deps only ----
FROM node:22-alpine3.21 AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci --omit=dev --no-audit --no-fund
COPY src ./src

# ---- runtime stage: small, non-root ----
FROM node:22-alpine3.21
ENV NODE_ENV=production
# Patch OS packages and drop npm/yarn (not needed at runtime; removes their bundled CVEs)
RUN apk upgrade --no-cache && rm -rf /usr/local/lib/node_modules/npm /usr/local/bin/npm /usr/local/bin/npx /opt/yarn*
WORKDIR /app
COPY --from=build --chown=node:node /app /app
USER node
EXPOSE 3000
HEALTHCHECK --interval=15s --timeout=3s --retries=5 CMD wget -qO- http://127.0.0.1:3000/health || exit 1
CMD ["node", "src/server.js"]
