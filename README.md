# Relatório de Produção de Obra

[![Testes](https://github.com/FelipeBarboza1990/relatorio-producao-obra/actions/workflows/tests.yml/badge.svg)](https://github.com/FelipeBarboza1990/relatorio-producao-obra/actions/workflows/tests.yml)

Automação do apontamento diário de produção de obra: um script lê o CSV com os lançamentos das equipes, aponta os erros de digitação, calcula produtividade, aderência à meta e horas paradas, e gera o relatório mensal em Excel (com formatação condicional e gráficos nativos) e gráficos PNG. Os dados são **sintéticos**, gerados com semente fixa; não são dados de nenhuma empresa.

**Problema.** Trabalhei mais de 6 anos em obra (Construlagos, Vile Romi, Masterpav) fazendo apontamento de produção, pesagem e controle de equipes à mão no Excel: copiar os lançamentos do dia, conferir linha por linha, somar por equipe, comparar com a meta e montar o resumo do mês. Erro de digitação (campo em branco, número com sinal trocado, lançamento repetido) só aparecia quando o total não batia. Este projeto faz esse trabalho com um comando: valida tudo, separa as linhas com problema e entrega a planilha pronta.

![Aba Resumo do relatório de novembro/2026](docs/01_resumo_excel.png)

A imagem acima é montada com matplotlib a partir dos mesmos números da aba Resumo; não é um print do Excel. O arquivo de exemplo gerado está em [`docs/relatorio_producao_2026-11.xlsx`](docs/relatorio_producao_2026-11.xlsx).

## Stack

- Python 3.12: pandas (validação e KPIs), openpyxl (Excel formatado, formatação condicional, gráficos nativos), matplotlib (PNG)
- argparse para a linha de comando
- pytest para os testes

## Fonte dos dados

| Dado | Origem | Link exato |
|---|---|---|
| Apontamentos diários de produção, 01/06/2026 a 30/11/2026 | **Sintético**, gerado por `src/gerar_dados.py` com `numpy.random.default_rng(42)` | não se aplica (arquivo `data/raw/apontamentos.csv`, 1.316 linhas, 165 KB) |

Data de geração: 23/12/2026. Rodar `python -m src.gerar_dados` gera o mesmo arquivo de novo, linha por linha.

Como a base é gerada:

- **3 obras fictícias** com **10 equipes**: pavimentação de estrada vicinal (terraplenagem, CBUQ, drenagem), loteamento (subleito, meio-fio, vala de esgoto) e galpão logístico (sapatas, piso industrial, pátio). Cada equipe tem serviço, unidade (m³, m², t ou m), meta diária e produtividade média por hora em `src/config.py`.
- **Um apontamento por equipe por dia útil** (segunda a sexta), jornada de 8 h.
- **Chuva** para a obra inteira no dia, com chance que sobe de 6–8% (jun a ago) para 22% (out) e 30% (nov), parando de 2 a 8 h.
- **Quebra de equipamento**: 6% dos dias nas equipes com máquina pesada (terraplenagem e pavimento), 2% nas outras. **Falta de material**: 4%.
- Quantidade = produtividade por hora × horas trabalhadas × um fator aleatório (média 1, desvio 10%).
- **Erros de digitação de propósito** em 2% das linhas: encarregado em branco, quantidade negativa, parada sem motivo e apontamento repetido.

Os números deste README medem a ferramenta e a base sintética, não uma obra real.

## Arquitetura

```mermaid
flowchart LR
    G[gerar_dados.py<br>base sintética] --> R[(data/raw/<br>apontamentos.csv)]
    R --> V[validacao.py<br>6 regras]
    V -->|linhas válidas| K[kpis.py<br>produtividade, aderência,<br>paradas, ranking, semanas]
    V -->|inconsistências| X
    K --> X[relatorio_excel.py<br>openpyxl]
    K --> P[graficos.py<br>matplotlib]
    X --> S[(saida/relatorio_producao_AAAA-MM.xlsx)]
    P --> D[(docs/*.png)]
```

`src/gerar_relatorio.py` chama tudo em ordem. Se o CSV padrão não existir, ele gera a base antes.

**Regras de validação** (`src/validacao.py`). Cada linha com problema vai para a aba de inconsistências com o número da linha no CSV e fica fora dos KPIs:

| Regra | Quando dispara |
|---|---|
| campo obrigatório vazio | data, obra, frente, equipe, encarregado, serviço, unidade, quantidade, horas trabalhadas ou meta em branco (o detalhe diz quais) |
| quantidade negativa | quantidade < 0 |
| horas inválidas | horas negativas ou trabalhadas + paradas acima de 24 |
| parada sem motivo | horas paradas > 0 e motivo em branco |
| motivo desconhecido | motivo fora de chuva, falta de material, quebra de equipamento |
| apontamento duplicado | mesma data, obra, equipe e serviço; a primeira ocorrência fica |

**KPIs** (`src/kpis.py`):

- **Produtividade** = quantidade / horas trabalhadas (unidade do serviço por hora).
- **Aderência à meta** = quantidade / meta diária. Como cada equipe tem uma unidade, os totais por obra e por semana usam a média das aderências, nunca a soma de m³ com metros.
- **Horas paradas por motivo** e por obra, e % das horas paradas sobre as horas totais.
- **Ranking de equipes** por aderência no mês, com dias em que a meta foi batida.
- **Curva semanal** da aderência média por obra (semana começando na segunda).

**O Excel gerado** tem:

- **Resumo**: bloco de indicadores, tabela por obra, ranking de equipes com escala de cores na aderência (vermelho abaixo de 80%, amarelo perto de 95%, verde a partir de 110%) e barra de dados nas horas paradas, tabela de horas paradas por motivo com gráfico de barras empilhadas nativo do Excel, e curva semanal com gráfico de linhas nativo.
- **Uma aba por obra**: todos os apontamentos válidos do mês, com aderência em vermelho abaixo de 80% e verde a partir de 100%, filtro e cabeçalho congelado.
- **Inconsistências**: as linhas que caíram na validação naquele mês.

## Resultados (novembro/2026, base sintética)

Comando: `python -m src.gerar_relatorio --mes 2026-11`.

- **Tempo**: 1,47 s para ler e validar as 1.316 linhas dos 6 meses, calcular os KPIs, gravar o Excel e os 4 PNG (medido pelo próprio script, com a geração da base incluída). Sem os gráficos, o relatório de agosto saiu em 0,30 s.
- **Validação**: 26 inconsistências em 26 linhas da base inteira (7 campos vazios, 7 quantidades negativas, 6 duplicados, 6 paradas sem motivo); 1.290 linhas válidas. Em novembro foram 4: 2 duplicados, 1 quantidade negativa e 1 parada sem motivo.
- **Novembro**: 208 apontamentos válidos de 10 equipes em 21 dias úteis, 1.266 h trabalhadas e 398 h paradas (23,9% das horas). Aderência média à meta de 75,0%; só 26,4% dos apontamentos bateram a meta.
- **Chuva**: 356 das 398 h paradas de novembro (89,4%). Nos 6 meses, a chuva respondeu por 899 de 1.145 h paradas (78,5%); quebra de equipamento, 139 h (12,1%); falta de material, 107 h (9,3%). As horas paradas foram de 120 h em junho para 398 h em novembro.
- **Ranking de novembro**: PIS-01 (execução de piso) em 1º com 85,9% da meta; MEI-01 (meio-fio) em último com 62,3%. O loteamento foi a obra com mais horas paradas (30,0% das horas).
- **Comparação**: agosto, mês seco, teve aderência média de 90,2% e 10,9% de horas paradas.

Esses resultados saem do jeito que a base foi gerada (chance de chuva maior em novembro), e servem para mostrar que o relatório evidencia o efeito; não dizem nada sobre uma obra real.

| | |
|---|---|
| ![Aderência por equipe](docs/02_aderencia_equipes.png) | ![Curva semanal](docs/03_curva_semanal.png) |
| ![Horas paradas por mês](docs/04_horas_paradas_por_mes.png) | |

## Como executar

Pré-requisito: Python 3.12.

```bash
git clone https://github.com/FelipeBarboza1990/relatorio-producao-obra.git
cd relatorio-producao-obra
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

# relatório de um mês (gera a base sintética se ela não existir)
python -m src.gerar_relatorio --mes 2026-11

# outras opções
python -m src.gerar_relatorio --mes 2026-10 --sem-graficos
python -m src.gerar_relatorio --mes 2026-11 --entrada meus_apontamentos.csv --saida relatorios/

# gerar a base sintética de novo
python -m src.gerar_dados

# testes
pytest
```

O relatório sai em `saida/relatorio_producao_AAAA-MM.xlsx` e os gráficos em `docs/`. Para usar com dados próprios, basta um CSV com as colunas de `COLUNAS` em `src/config.py` (data no formato AAAA-MM-DD).

## Testes

`pytest` roda 14 testes, sem acesso à rede:

- `tests/test_validacao.py`: linhas corretas passam; campo vazio informa quais campos e a linha certa do CSV; quantidade negativa, parada sem motivo e motivo desconhecido; horas acima de 24; duplicado mantém a primeira ocorrência; linha com dois erros sai uma vez só dos KPIs; arquivo sem coluna obrigatória dá erro.
- `tests/test_kpis.py`: base pequena com números conhecidos; confere o filtro do mês, a aderência por apontamento, o resumo (horas, % paradas, % de meta batida), produtividade e aderência do ranking, horas paradas por motivo e obra, a curva semanal, e que o gerador produz a mesma base com a mesma semente.

## Estrutura

```
relatorio-producao-obra/
├── data/
│   └── raw/apontamentos.csv    # base sintética (1.316 linhas)
├── docs/                       # PNG gerados e um .xlsx de exemplo
├── src/
│   ├── config.py               # caminhos, colunas, obras e equipes fictícias
│   ├── gerar_dados.py          # gera a base sintética
│   ├── validacao.py            # leitura do CSV e regras de validação
│   ├── kpis.py                 # cálculo dos indicadores
│   ├── relatorio_excel.py      # monta o .xlsx com openpyxl
│   ├── graficos.py             # gera os PNG
│   └── gerar_relatorio.py      # linha de comando (--mes)
└── tests/                      # pytest
```

`saida/` é gerada pelo script e fica fora do Git.

## Limitações

- **Dados sintéticos.** Os padrões (chuva, quebra, falta de material) foram escolhidos por mim com base no que vivi em obra, não medidos. Os números servem para testar a ferramenta.
- **A imagem do resumo não é um print do Excel.** É um desenho com matplotlib dos mesmos números; os gráficos nativos só aparecem abrindo o `.xlsx`.
- **Uma linha por equipe e serviço no dia.** Se a equipe fizer dois serviços no mesmo dia, são duas linhas; se lançar o mesmo serviço duas vezes (por exemplo, manhã e tarde), a segunda vira duplicado. Em uma obra real isso pede uma coluna de turno.
- **A meta é fixa por equipe.** Não considera meta reduzida em dia de chuva nem mudança de frente.
- **Uma parada por apontamento.** Se no mesmo dia houve chuva e quebra, só um motivo é registrado.
- **Linha com erro sai dos KPIs.** Não há correção automática; o relatório mostra a linha para o encarregado corrigir na origem.
- A última semana de novembro tem só um dia útil (30/11), o que pesa no último ponto da curva semanal.

## Autor

**Felipe Barboza** · [LinkedIn](https://www.linkedin.com/in/felipe-barboza) · [GitHub](https://github.com/FelipeBarboza1990)

Licença MIT.
