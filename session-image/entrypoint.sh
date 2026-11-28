#!/bin/bash
# Levanta dockerd en segundo plano.
# dockerd-entrypoint.sh (incluido en docker:dind) aplica los módulos de kernel necesarios.
dockerd-entrypoint.sh dockerd >/var/log/dockerd.log 2>&1 &

# Espera a que dockerd responda antes de abrir la shell.
# Sin esto el aprendiz ve "Cannot connect to the Docker daemon" al abrir el terminal.
timeout=15
until docker info >/dev/null 2>&1 || [ $timeout -le 0 ]; do
  sleep 1
  timeout=$((timeout - 1))
done

# La autenticación la gestiona el portal de la app vía Traefik forwardAuth.
exec ttyd -W -p 7681 bash
