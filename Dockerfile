# Aanvi — free, local-first, Python standard library only.
#   docker build -t aanvi .
#   docker run -p 8765:8765 -v aanvi-data:/app/data aanvi
# The volume persists profiles/memories. Put it behind Tailscale or
# HTTPS; always use a profile password beyond your own device.
FROM python:3.12-slim
WORKDIR /app
COPY . .
ENV AANVI_HOST=0.0.0.0 AANVI_PORT=8765 AANVI_DATA_DIR=/app/data
RUN mkdir -p /app/data
VOLUME ["/app/data"]
EXPOSE 8765
HEALTHCHECK --interval=30s --timeout=3s \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/health')" || exit 1
CMD ["python3", "server.py"]
