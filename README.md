<p align="center">
  <img src="assets/logo.svg" alt="Plutus" width="280">
</p>

<p align="center">
  <b>Controle de finanças pessoais em Python</b><br>
  Importe o extrato do banco, veja para onde vai o seu dinheiro e acompanhe seus orçamentos.
</p>

<p align="center">
  <a href="../../actions/workflows/ci.yml"><img src="../../actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/python-3.12%2B-3776AB?logo=python&logoColor=white" alt="Python 3.12+">
  <img src="https://img.shields.io/badge/streamlit-app-FF4B4B?logo=streamlit&logoColor=white" alt="Streamlit">
  <img src="https://img.shields.io/badge/testes-107%20passando-10b981" alt="107 testes">
  <img src="https://img.shields.io/badge/cobertura-100%25%20do%20núcleo-10b981" alt="Cobertura">
  <img src="https://img.shields.io/badge/licença-MIT-7c3aed" alt="MIT">
</p>

> 🇬🇧 English summary [at the end](#-english).

![Demonstração do Plutus](docs/screenshots/plutus-demo.gif)

## 💡 O que é

O **Plutus** (nome do deus grego da riqueza) é um aplicativo web para organizar as finanças
pessoais. Você importa o extrato do banco em **CSV**, o Plutus separa os gastos por **categoria**
sozinho, mostra **gráficos**, avisa quando um **orçamento** passa de 80% ou de 100% e gera um
**relatório mensal em PDF**.

Foi criado como projeto de portfólio para praticar Python de ponta a ponta: leitura de arquivos,
banco de dados, análise de dados com pandas, gráficos, uma pitada de machine learning, testes
automatizados e integração contínua.

> Todos os dados de demonstração são **fictícios**.

## ✨ Funcionalidades

| | |
|---|---|
| 📥 **Importação de extratos CSV** | 3 formatos comuns de bancos brasileiros prontos (conta digital, banco tradicional com `;` e fatura de cartão) e **mapeamento de colunas** para qualquer outro. Detecta o formato sozinho e **não duplica** lançamentos importados de novo. |
| ✍️ **Lançamentos manuais** | Receitas e despesas digitadas à mão, com validação. |
| 🏷️ **Categorização automática** | Regras de palavra-chave **editáveis** (ex.: "ifood" → Alimentação). A regra mais específica vence. |
| 🧠 **IA opcional** | Classificador com **scikit-learn** treinado com os lançamentos que você já categorizou. Só entra quando nenhuma regra encontra a categoria. |
| 🎯 **Orçamentos mensais** | Limite por categoria com alertas de **atenção (80%)** e **estouro (100%)**. |
| 📊 **Painel** | Gastos por categoria, evolução mês a mês, receitas x despesas, saldo acumulado e maiores despesas. |
| 🔎 **Filtros** | Por período, categoria, tipo e busca por texto (sem se importar com acentos). |
| 📄 **Relatório PDF** | Resumo do mês com gráficos, orçamentos e maiores gastos ([exemplo](docs/exemplo-relatorio.pdf)). |
| 📗 **Exportação** | CSV no padrão do Excel brasileiro e planilha `.xlsx`. |
| 🇧🇷 **Padrão brasileiro** | Tela em português, valores em `R$ 1.234,56` e datas em `dd/mm/aaaa`. |

## 🖼️ Telas

| Painel | Lançamentos |
|---|---|
| ![Painel](docs/screenshots/01-painel.png) | ![Lançamentos](docs/screenshots/02-lancamentos.png) |
| **Importar extrato** | **Orçamentos** |
| ![Importar](docs/screenshots/03-importar.png) | ![Orçamentos](docs/screenshots/04-orcamentos.png) |
| **Regras de categorização** | **IA (scikit-learn)** |
| ![Regras](docs/screenshots/05-regras.png) | ![IA](docs/screenshots/06-ia.png) |
| **Relatórios** | **Boas-vindas** |
| ![Relatórios](docs/screenshots/07-relatorios.png) | ![Boas-vindas](docs/screenshots/00-boas-vindas.png) |

> 📘 **Guia completo em PDF** (para iniciantes): [docs/GUIA.pdf](docs/GUIA.pdf). Explica como publicar
> no GitHub, como rodar, como o projeto foi construído e como apresentá-lo no LinkedIn.

## 🚀 Como rodar

Pré-requisito: **Python 3.12 ou mais novo** ([python.org](https://www.python.org/downloads/)).

```bash
# 1. Entre na pasta do projeto
cd plutus-financas

# 2. Crie e ative um ambiente virtual (uma "caixinha" só para as bibliotecas do projeto)
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate         # Windows (PowerShell)

# 3. Instale as dependências
pip install -e ".[dev]"

# 4. Rode o app
streamlit run app.py
```

O navegador abre em `http://localhost:8501`. Na tela inicial, clique em
**"Carregar dados de demonstração"** para ver o Plutus funcionando com 6 meses de dados fictícios.

Os dados ficam no arquivo `data/plutus.db` (SQLite). Para usar outro arquivo, defina a variável
de ambiente `PLUTUS_DB`.

### Com Docker

```bash
docker build -t plutus .
docker run -p 8501:8501 plutus
```

## 🧪 Testes e qualidade

```bash
pytest --cov      # 107 testes, cobertura de 100% do núcleo (plutus/core)
ruff check .      # lint (estilo e erros comuns)
ruff format --check .
mypy              # checagem de tipos
```

O GitHub Actions roda tudo isso (e o build da imagem Docker) a cada `push`
([.github/workflows/ci.yml](.github/workflows/ci.yml)).

Os testes cobrem formatação brasileira, importação dos 3 formatos e de arquivos com erro,
regras, IA, orçamentos, cálculos do painel, banco de dados, PDF, exportação e também
a interface, com o `AppTest` do próprio Streamlit (clica nos botões sem abrir o navegador).

## 🗂️ Estrutura

```
plutus-financas/
├── app.py                  # ponto de entrada do Streamlit (menu de páginas)
├── plutus/
│   ├── core/               # regras de negócio, sem nada de interface (100% testado)
│   │   ├── models.py       # modelos validados com pydantic (Transacao, Regra, Orcamento)
│   │   ├── database.py     # SQLite: tabelas e consultas
│   │   ├── importer.py     # leitura de CSV e mapeamento de colunas
│   │   ├── categorizer.py  # regras de palavra-chave
│   │   ├── ml.py           # classificador opcional (scikit-learn)
│   │   ├── budgets.py      # orçamentos e alertas de 80%/100%
│   │   ├── analytics.py    # filtros, totais e agrupamentos (pandas)
│   │   ├── report.py       # relatório mensal em PDF (fpdf2 + matplotlib)
│   │   ├── exporters.py    # CSV e Excel
│   │   ├── formatting.py   # R$ 1.234,56, dd/mm/aaaa, textos sem acento
│   │   ├── demo.py         # gerador dos dados fictícios
│   │   └── servicos.py     # casos de uso que juntam as peças
│   └── ui/                 # interface Streamlit (páginas, gráficos Plotly, filtros)
├── data/exemplos/          # 3 extratos CSV fictícios em formatos diferentes
├── tests/                  # testes com pytest
├── scripts/                # gerar exemplos, tirar prints e gravar o GIF
├── docs/                   # prints, relatório de exemplo e guia em PDF
├── Dockerfile
└── pyproject.toml          # dependências e configuração das ferramentas
```

**Por que separar `core` e `ui`?** A lógica não depende da tela. Assim ela é testada com o pytest
sem abrir o navegador, e a interface poderia ser trocada (por uma API, por exemplo) sem reescrever
os cálculos.

## 📚 O que eu aprendi

- **pandas** para agrupar, filtrar e somar dados (o coração do painel).
- **SQLite** com SQL parametrizado (`?`) para evitar SQL injection.
- **pydantic** para validar dados antes de gravar.
- Lidar com o mundo real dos CSVs: `;` x `,`, `1.234,56` x `1234.56`, `latin-1` x `UTF-8`.
- Evitar duplicidade com um *hash* de cada lançamento.
- **Machine learning** na prática: TF-IDF + Regressão Logística e validação cruzada.
- Gerar **PDF** com gráficos e **Excel** pelo código.
- **Testes automatizados** (incluindo a interface), **lint**, **tipagem** e **CI** no GitHub Actions.
- Empacotar com **Docker**.

## ⚠️ Limitações conhecidas

- Uso local e de uma pessoa só: não há login nem sincronização entre dispositivos.
- O modelo de IA fica na memória enquanto o app está aberto (é só treinar de novo).
- A acurácia mostrada da IA é otimista nos dados de demonstração, porque boa parte do treino
  vem das próprias regras.
- Importa CSV; OFX e PDF de extrato não são suportados.

## 📝 Licença

[MIT](LICENSE). Nome sugerido para o repositório no GitHub: **`plutus-financas`**.

---

## 🇬🇧 English

**Plutus** is a personal finance tracker built with **Python, Streamlit, pandas, Plotly and
SQLite**. It imports bank statements from CSV (three common Brazilian layouts plus a custom
column mapper, with duplicate detection), categorizes transactions with editable keyword rules
and an optional **scikit-learn** classifier, tracks monthly budgets with 80%/100% alerts, shows an
interactive dashboard, and exports a monthly **PDF report** plus CSV/Excel files.

The business logic lives in `plutus/core`, fully decoupled from the UI and covered by
**107 pytest tests (100% coverage of the core)**, including UI smoke tests with Streamlit's
`AppTest`. Code quality is enforced with **ruff** and **mypy**, and **GitHub Actions** runs lint,
type checks, tests and a Docker build on every push. The UI is in Brazilian Portuguese
(BRL currency, dd/mm/yyyy dates). All demo data is fictitious.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
streamlit run app.py   # then click "Carregar dados de demonstração"
pytest --cov
```
