# Smart Pole demo on a Hugging Face Space (Docker SDK).
# Built from the folder export_space.py makes, so the paths below are relative to the repo root.

# 1. The web app
FROM node:20-slim AS web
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
# Spaces run the container as user 1000
RUN useradd -m -u 1000 user
WORKDIR /home/user/app
COPY backend/requirements.txt backend/requirements.txt
RUN pip install -r backend/requirements.txt
COPY --chown=1000 backend/ backend/
COPY --chown=1000 --from=web /web/dist frontend/dist
COPY --chown=1000 start.sh start.sh
USER 1000
EXPOSE 7860
CMD ["bash", "start.sh"]
