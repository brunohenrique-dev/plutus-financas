"""Recria os CSVs de exemplo em data/exemplos (dados fictícios).

Uso:  python scripts/gerar_exemplos.py
"""

from plutus.core.demo import escrever_exemplos

if __name__ == "__main__":
    for caminho in escrever_exemplos():
        print(f"Gerado: {caminho}")
