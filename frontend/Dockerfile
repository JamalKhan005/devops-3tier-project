# Static files served by an unprivileged nginx (runs as non-root, port 8080).
FROM nginxinc/nginx-unprivileged:1.27-alpine3.21
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY index.html style.css app.js /usr/share/nginx/html/
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=3s --retries=5 CMD wget -qO- http://localhost:8080/nginx-health || exit 1
