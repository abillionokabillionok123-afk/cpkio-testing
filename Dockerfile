FROM python:3.12-slim
WORKDIR /app
COPY app.py bank.json coaster.json mill.json ./
COPY public ./public
ENV PORT=8000 DB_PATH=/data/cpkio.sqlite3 COOKIE_SECURE=1 PYTHONDONTWRITEBYTECODE=1
EXPOSE 8000
CMD ["python", "app.py"]

