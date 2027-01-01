FROM node:22-bookworm-slim
WORKDIR /app/backend
COPY backend/package*.json ./
RUN npm ci --omit=dev
COPY backend/ ./
COPY shared/ /app/shared/
USER node
EXPOSE 3000
CMD ["node","server.js"]
