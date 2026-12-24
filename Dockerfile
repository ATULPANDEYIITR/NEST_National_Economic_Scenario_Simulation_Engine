FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8000 \
    NEST_LOG_LEVEL=INFO

WORKDIR /app
COPY --chown=10001:10001 main.py ./main.py
COPY --chown=10001:10001 nest ./nest
COPY --chown=10001:10001 web ./web

USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/api/health', timeout=3).read()" || exit 1

ENTRYPOINT ["python", "main.py", "serve"]
CMD ["--host", "0.0.0.0", "--port", "8000"]
