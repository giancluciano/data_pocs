FROM python:3.13-slim
RUN pip install --no-cache-dir "psycopg[binary]==3.3.9"
WORKDIR /app
COPY app.py .
CMD ["python", "-u", "app.py"]
