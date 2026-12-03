FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY qualification-requirements.json job-instructions.json consent.py questionnaire.py accounts.py messaging.py testbanks.py protocols.py database.py app.py operator-primary.json operator-secondary.json electrician-combined.json mechanic-combined.json laguna.json cashier-prices.json cleaner.json bank.json coaster.json mill.json seventh-mechanic.json seventh-electrician.json coaster-mechanic.json coaster-electrician.json mill-mechanic.json mill-electrician.json cashier.json initial-operator.json tower-operator.json tower-mechanic.json tower-electrician.json ./
COPY electrical-group3.json test_technical_ticket_size.py appeals.py test_result_review.py ./
COPY public ./public
COPY sources ./sources
RUN python -m unittest -v test_technical_ticket_size test_result_review
ENV PORT=8000 DB_PATH=/data/cpkio.sqlite3 COOKIE_SECURE=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=10s --start-period=60s --retries=5 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT', '8000') + '/health', timeout=8)" || exit 1
CMD ["python", "app.py"]




