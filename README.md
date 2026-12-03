# CLI-de-finan-as-em-Python
CLI de finanças  em Python, com SQLite e só a biblioteca padrão, sem dependências externas.

[![CI](https://github.com/bpaulino5/CLI-de-financas-em-Python/actions/workflows/ci.yml/badge.svg)](https://github.com/bpaulino5/CLI-de-financas-em-Python/actions)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Aplicação de linha de comando para controlar finanças pessoais: registre receitas e despesas, filtre por categoria, tipo ou período, veja um resumo do mês e exporte tudo para JSON ou CSV. Sem dependências externas.



## 1. O problema e a solução

Planilhas são ótimas, mas abrir uma só para anotar um café de R$ 8 atrapalha o hábito de registrar gastos. O **fincli** permite anotar em segundos, direto do terminal, e responde perguntas como *"quanto gastei em mercado neste mês?"* e *"qual foi meu saldo em dezembro?"*.

**O que ele faz**

- Registra receitas e despesas com valor, categoria, data e descrição
- Lista e filtra por categoria, tipo, intervalo de datas ou mês inteiro
- Gera resumo (receitas, despesas, saldo e % por categoria)
- Remove lançamentos e exporta dados para JSON/CSV
- Guarda tudo localmente em SQLite

## 2. Tecnologias

| Tecnologia | Uso |
|---|---|
| Python 3.10+ | Linguagem |
| `argparse` | Subcomandos e validação de argumentos |
| `sqlite3` | Persistência local |
| `dataclasses`, `enum`, `decimal` | Modelagem do domínio e dinheiro sem erros de float |
| `json`, `csv` | Exportação |
| `pytest` | Testes automatizados |
| `ruff` | Lint |
| GitHub Actions | CI (lint + testes em Python 3.10, 3.11 e 3.12) |

## 3. Como instalar e rodar

Pré-requisito: Python 3.10 ou superior.

```bash
# 1. Clone o repositório
git clone https://github.com/bpaulino5/CLI-de-financas-em-Python.git
cd fincli

# 2. Crie e ative um ambiente virtual
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Instale o projeto (com as ferramentas de desenvolvimento)
pip install -e ".[dev]"

# 4. (Opcional) Configure o ambiente
cp .env.example .env

# 5. Confirme que está funcionando
fin --version
```

Sem instalar, também é possível rodar com `python -m fincli` (a partir da pasta `src`, ou com `PYTHONPATH=src`).

### Configuração (`.env`)

| Variável | Padrão | Descrição |
|---|---|---|
| `FINCLI_DB_PATH` | `~/.fincli/fincli.db` | Onde o banco SQLite é guardado |
| `FINCLI_CURRENCY` | `R$` | Símbolo exibido nos valores |
| `FINCLI_DEFAULT_CATEGORY` | `outros` | Categoria usada quando `-c` é omitido |

Variáveis já definidas no seu shell têm prioridade sobre o `.env`.

### Exemplos de uso

**Registrar lançamentos**

```console
$ fin add 3500 -c salario -t receita -d "Salário de dezembro" --date 2026-12-05
Receita #1 registrada: R$ 3.500,00 em 'salario' (05/12/2026).

$ fin add 45,90 -c alimentacao -d "Almoço com a equipe" --date 2026-12-01
Despesa #2 registrada: R$ 45,90 em 'alimentacao' (01/12/2026).

$ fin add 129.9 -c mercado -d "Compras da semana" --date 2026-12-02
Despesa #3 registrada: R$ 129,90 em 'mercado' (02/12/2026).
```

> Sem `--date`, usa a data de hoje. Sem `-t`, o lançamento é uma despesa. O valor aceita vírgula ou ponto como separador decimal.

**Listar e filtrar**

```console
$ fin list --month 2026-12
ID  Data        Tipo     Categoria          Valor  Descrição
--  ----------  -------  -----------  -----------  -------------------
1   05/12/2026  receita  salario      R$ 3.500,00  Salário de dezembro
4   03/12/2026  despesa  lazer          -R$ 89,00  Cinema
3   02/12/2026  despesa  mercado       -R$ 129,90  Compras da semana
2   01/12/2026  despesa  alimentacao    -R$ 45,90  Almoço com a equipe

4 transação(ões).

$ fin list -c mercado --from 2026-12-01 -n 10
```

**Resumo**

```console
$ fin summary --month 2026-12
Resumo (01/12/2026 a 31/12/2026)
  Receitas: R$ 3.500,00
  Despesas:   R$ 264,80
  Saldo:    R$ 3.235,20

Despesas por categoria
  mercado      R$ 129,90   49,1%
  lazer         R$ 89,00   33,6%
  alimentacao   R$ 45,90   17,3%
```

**Exportar e remover**

```console
$ fin export -f csv -o exports/dezembro.csv --month 2026-12
4 transação(ões) exportada(s) para exports/dezembro.csv.

$ fin delete 4
Transação #4 removida.
```

**Erros claros**

```console
$ fin add abc
fin add: error: argument amount: Valor inválido: 'abc'. Use algo como 45.90 ou 45,90.

$ fin delete 99
Erro: Transação #99 não encontrada.
```

Veja todos os comandos com `fin --help` e `fin <comando> --help`.

## 4. Testes

```bash
pytest          # roda toda a suíte
ruff check .    # lint
```

Os testes usam um banco SQLite temporário (`tmp_path`), então não tocam nos seus dados reais.

## 5. Estrutura do projeto

```
fincli/
├── src/fincli/
│   ├── cli.py          # argparse: traduz comandos em chamadas às outras camadas
│   ├── models.py       # Transaction, enums, erros e parsing/validação (valores em centavos)
│   ├── storage.py      # repositório SQLite (consultas parametrizadas)
│   ├── services.py     # regras de negócio puras (resumo)
│   ├── formatting.py   # tabelas e valores monetários para o terminal
│   ├── exporters.py    # exportação JSON/CSV
│   └── config.py       # variáveis de ambiente e .env
├── tests/              # pytest
├── .github/workflows/  # CI
├── .env.example
├── .gitignore
├── pyproject.toml
└── LICENSE
```

**Decisões de design**

- **Camadas separadas:** a CLI não conhece SQL e o banco não conhece `argparse`. Trocar SQLite por outro armazenamento mexe só em `storage.py`.
- **Dinheiro em centavos (`int`):** evita erros de arredondamento de `float` (`0.1 + 0.2 != 0.3`).
- **Injeção de dependência:** `main(argv, settings)` recebe a configuração por parâmetro, o que permite testar a CLI inteira sem mexer no ambiente.
- **Erros esperados vs. bugs:** erros do usuário viram mensagens limpas e código de saída diferente de zero; bugs reais continuam mostrando o traceback.


