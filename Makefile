# Atalhos (opcionais) para quem usa Linux/macOS. No Windows, rode os comandos direto.
.PHONY: instalar rodar testes lint tipos verificar

instalar:
	pip install -e ".[dev]"

rodar:
	streamlit run app.py

testes:
	pytest --cov

lint:
	ruff check . && ruff format --check .

tipos:
	mypy

verificar: lint tipos testes
