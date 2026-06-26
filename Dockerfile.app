FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app_vulneravel.py .
COPY app_segura.py .

# Criar diretório de logs
RUN mkdir -p /app/logs

EXPOSE 5000 5001
