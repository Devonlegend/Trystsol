FROM node:22-alpine

WORKDIR /app
ENV NODE_ENV=production
ENV PORT=8790

COPY package.json package-lock.json ./
RUN npm ci

COPY tsconfig.json ./
COPY src ./src
RUN npm run build && npm prune --omit=dev

EXPOSE 8790
CMD ["node", "dist/server.js"]
