FROM python:3.12-slim

WORKDIR /app

RUN adduser --disabled-password --gecos "" collector

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY collector.py .

USER collector

CMD ["python", "-u", "collector.py"]
