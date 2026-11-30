FROM docker:dind

RUN apk add --no-cache bash ttyd

ENV DOCKER_TLS_CERTDIR=""

COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

EXPOSE 7681

# Verifica que ttyd esté escuchando. El contenedor pasa a "healthy" ~15 s
# después del arranque.
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=3 \
  CMD wget -q -O /dev/null http://127.0.0.1:7681 || exit 1

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
