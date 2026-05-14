FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bridge.py .
# config/ est monté en volume au runtime (docker-compose), pas inclus dans l'image

RUN adduser --disabled-password --gecos "" bridgeuser
USER bridgeuser

CMD ["python", "bridge.py"]
