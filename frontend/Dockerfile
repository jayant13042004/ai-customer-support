FROM node:24-alpine AS builder
WORKDIR /ui
COPY package*.json ./
RUN npm ci
COPY index.html src.jsx style.css ./
RUN npm run build
FROM nginx:alpine
COPY --from=builder /ui/dist /usr/share/nginx/html
