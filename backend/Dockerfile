FROM node:22 AS frontend
WORKDIR /frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ backend/
COPY ml/ ml/
COPY scripts/start.py scripts/start.py
COPY --from=frontend /frontend/dist frontend/dist
CMD ["python", "scripts/start.py", "--skip-build", "--host", "0.0.0.0"]
