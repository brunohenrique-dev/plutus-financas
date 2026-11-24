# Imagem do Plutus: Python 3.12 enxuto + dependências + app Streamlit.
FROM python:3.12-slim

# Evita arquivos .pyc e mostra os logs na hora.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PLUTUS_DB=/app/data/plutus.db

WORKDIR /app

# Copiamos primeiro só o necessário para instalar as dependências:
# assim o Docker reaproveita essa etapa (cache) quando só o código muda.
COPY pyproject.toml README.md LICENSE ./
COPY plutus ./plutus
RUN pip install .

COPY app.py ./
COPY .streamlit ./.streamlit
COPY assets ./assets
COPY data/exemplos ./data/exemplos

# Usuário sem privilégios de administrador (boa prática de segurança).
RUN useradd --create-home plutus && chown -R plutus /app
USER plutus

EXPOSE 8501
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
