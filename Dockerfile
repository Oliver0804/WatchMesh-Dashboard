FROM python:3.12-slim

WORKDIR /app

# System deps for pyserial/meshtastic over USB
RUN apt-get update \
    && apt-get install -y --no-install-recommends udev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8080

# WATCHMESH_PORT (set via compose/env) makes the app auto-connect on startup.
CMD ["python", "app.py", "--host", "0.0.0.0", "--listen-port", "8080"]
