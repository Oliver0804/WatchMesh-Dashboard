# WatchMesh Dashboard — pure static SPA served by nginx.
# The browser (Chrome/Edge) talks to the Meshtastic node directly via the
# Web Serial API, so the container needs NO USB access and NO backend.
FROM nginx:alpine

# Serve the SPA at web root.
COPY static/ /usr/share/nginx/html/

EXPOSE 80
