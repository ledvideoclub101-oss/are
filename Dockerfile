# ── Dockerfile for the Are AI Baby MVP ──
# Multi-stage build: frontend (Vite) + backend (FastAPI)

# ── Stage 1: Build frontend ──
FROM node:20-alpine AS frontend-build

WORKDIR /app/frontend
COPY package.json ./
RUN npm install

COPY . .
RUN npm run build 2>&1 || echo "Frontend build may have warnings - check output"

# ── Stage 2: Backend + serve frontend ──
FROM python:3.12-slim

WORKDIR /app

# Install system deps
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy backend
COPY backend/ /app/backend/
COPY --from=frontend-build /app/frontend/dist/ /app/frontend/dist/

# Install Python deps
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

# Create data directories
RUN mkdir -p /app/backend/data/checkpoints

# Expose port
EXPOSE 8000

# Start FastAPI with static file serving
CMD ["uvicorn", "backend.api:app", "--host", "0.0.0.0", "--port", "8000"]
