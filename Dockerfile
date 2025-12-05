FROM node:22-slim AS frontend
WORKDIR /app
COPY package.json package-lock.json tsconfig.json ./
RUN npm ci
COPY frontend ./frontend
RUN npm run build

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
COPY --from=frontend /app/adoption/static/adoption/js ./adoption/static/adoption/js
RUN python manage.py collectstatic --noinput

EXPOSE 8000
CMD ["./entrypoint.sh"]
