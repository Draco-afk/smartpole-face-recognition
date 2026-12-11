# Smart Pole demo website on Render (free web service, Docker).
# Render builds it from the repository root (render.yaml: dockerContext "."), so paths below start there.
# .dockerignore at the root keeps the database, face photos, AI models and secrets out of the image.

# 1. The web app
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# 2. The server, the simulated cameras and the built web app
FROM python:3.12-slim
# tzdata: Thai time on every page and report; libglib2.0-0: OpenCV; curl: start.sh waits for the server with it
RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata libglib2.0-0 curl \
    && rm -rf /var/lib/apt/lists/*
ENV TZ=Asia/Bangkok DEMO_MODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN useradd -m -u 1000 user
WORKDIR /home/user/app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install -r backend/requirements.txt
COPY --chown=1000 backend/ backend/
COPY --chown=1000 --from=web /web/dist frontend/dist
COPY --chown=1000 deploy/render/start.sh start.sh
# backend/ itself was made by root (the requirements COPY above) and COPY --chown never re-owns a folder that
# already exists, so user 1000 could not create smartpole.db or media/ there: seed.py failed and so did the deploy
RUN chown 1000:1000 backend
USER 1000
# Render sends traffic to $PORT (10000 unless changed); start.sh listens there
EXPOSE 10000
CMD ["bash", "start.sh"]
