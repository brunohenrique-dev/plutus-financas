"""Classificador opcional com machine learning (scikit-learn).

Como funciona, em palavras simples:
1. Pegamos os lançamentos que o usuário já categorizou à mão.
2. Transformamos cada descrição em números (TF-IDF de pedaços de letras),
   para o computador conseguir "comparar" textos.
3. Treinamos uma Regressão Logística, que aprende qual categoria
   costuma vir com quais pedaços de texto.

As regras continuam sendo o padrão; a IA só é usada quando nenhuma regra
encontra a categoria e o usuário ligou essa opção.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import Pipeline, make_pipeline

from plutus.core.formatting import normalize_text

MINIMO_EXEMPLOS = 10  # abaixo disso não vale a pena treinar
MINIMO_CATEGORIAS = 2


@dataclass
class ResultadoTreino:
    exemplos: int
    categorias: int
    acuracia: float | None  # acurácia média da validação cruzada (0 a 1)


@dataclass
class Sugestao:
    categoria: str
    confianca: float  # probabilidade estimada pelo modelo (0 a 1)


class ClassificadorIA:
    """Pequeno classificador de texto para sugerir categorias."""

    def __init__(self, confianca_minima: float = 0.35) -> None:
        self.confianca_minima = confianca_minima
        self._modelo: Pipeline | None = None

    @property
    def treinado(self) -> bool:
        return self._modelo is not None

    @staticmethod
    def _novo_modelo() -> Pipeline:
        return make_pipeline(
            # "char_wb" usa pedaços de 2 a 4 letras: funciona bem com textos
            # curtos de extrato, como "PAG*IFOOD SP".
            TfidfVectorizer(preprocessor=normalize_text, analyzer="char_wb", ngram_range=(2, 4)),
            LogisticRegression(max_iter=2000, C=20.0, class_weight="balanced"),
        )

    def treinar(self, descricoes: Sequence[str], categorias: Sequence[str]) -> ResultadoTreino:
        """Treina o modelo. Lança ``ValueError`` se houver poucos dados."""
        if len(descricoes) != len(categorias):
            raise ValueError("descrições e categorias precisam ter o mesmo tamanho")
        contagem = Counter(categorias)
        if len(descricoes) < MINIMO_EXEMPLOS or len(contagem) < MINIMO_CATEGORIAS:
            raise ValueError(
                f"São necessários pelo menos {MINIMO_EXEMPLOS} lançamentos categorizados "
                f"em {MINIMO_CATEGORIAS} ou mais categorias para treinar."
            )

        # Validação cruzada: treina em parte dos dados e testa no resto,
        # algumas vezes, para estimar o quanto o modelo acerta.
        acuracia: float | None = None
        dobras = min(5, min(contagem.values()))
        if dobras >= 2:
            notas = cross_val_score(
                self._novo_modelo(), list(descricoes), list(categorias), cv=dobras
            )
            acuracia = float(notas.mean())

        self._modelo = self._novo_modelo()
        self._modelo.fit(list(descricoes), list(categorias))
        return ResultadoTreino(len(descricoes), len(contagem), acuracia)

    def sugerir(self, descricao: str) -> Sugestao | None:
        """Sugere uma categoria, ou ``None`` se a confiança for baixa."""
        if self._modelo is None:
            return None
        probabilidades = self._modelo.predict_proba([descricao])[0]
        melhor = int(probabilidades.argmax())
        confianca = float(probabilidades[melhor])
        if confianca < self.confianca_minima:
            return None
        categoria = str(self._modelo.classes_[melhor])
        return Sugestao(categoria, confianca)
