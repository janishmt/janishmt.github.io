FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

# Correctifs de sécurité du système et des outils pip
RUN apt-get update && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir --upgrade pip

COPY requirements.txt .
# setuptools / wheel ne servent qu'à l'installation : on les retire de l'image finale
RUN pip install --no-cache-dir -r requirements.txt \
    && (pip uninstall -y setuptools wheel || true) \
    && find / -path /proc -prune -o -type d -name "setuptools*" -print 2>/dev/null | xargs rm -rf

COPY app ./app

# Utilisateur non-root
RUN useradd --create-home appuser
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
