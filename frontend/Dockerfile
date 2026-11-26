FROM node:lts-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --legacy-peer-deps
COPY . .
ARG VITE_SHOW_DEMO_HINT=false
ARG VITE_MAX_UPLOAD_MB=10
ENV VITE_SHOW_DEMO_HINT=${VITE_SHOW_DEMO_HINT}
ENV VITE_MAX_UPLOAD_MB=${VITE_MAX_UPLOAD_MB}
RUN npm run build

FROM nginx:alpine AS runtime
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html
ENV NGINX_ENVSUBST_FILTER=^API_UPSTREAM$
ENV API_UPSTREAM=http://host.docker.internal:8000
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 CMD wget -q -O /dev/null http://127.0.0.1/healthz || exit 1
