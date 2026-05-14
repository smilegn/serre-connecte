FROM python:3.12-slim

WORKDIR /app

# Dépendances d'abord — couche cachée tant que requirements.txt ne change pas
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY simulator.py .

# Utilisateur non-root : pas de pip install, pas d'écriture en dehors de /app
RUN adduser --disabled-password --gecos "" simuser
USER simuser

CMD ["python", "simulator.py"]
