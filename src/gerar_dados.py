"""Gera a base SINTÉTICA de apontamentos diários de produção (3 obras, jun a nov/2026).

Os dados não são de nenhuma empresa real. Os padrões imitam o que acontece em obra:
- chuva mais frequente em outubro e novembro, parando a obra inteira naquele dia;
- quebra de equipamento mais comum nas equipes com máquina pesada (terraplenagem e pavimento);
- falta de material de vez em quando;
- alguns erros de digitação (campo vazio, quantidade negativa, linha repetida) para a validação achar.
"""

import logging

import numpy as np
import pandas as pd

from src.config import ARQ_APONTAMENTOS, COLUNAS, DATA_FIM, DATA_INICIO, OBRAS, SEMENTE, configurar_log

logger = logging.getLogger(__name__)

JORNADA_HORAS = 8.0

# Chance de chover forte o bastante para parar a obra, por mês
CHANCE_CHUVA = {6: 0.08, 7: 0.06, 8: 0.07, 9: 0.12, 10: 0.22, 11: 0.30}

# Equipes com máquina pesada quebram mais
PREFIXOS_MAQUINA_PESADA = ("TER", "PAV")


def gerar_apontamentos(semente: int = SEMENTE) -> pd.DataFrame:
    """Monta um apontamento por equipe e dia útil (segunda a sexta)."""
    rng = np.random.default_rng(semente)
    dias = pd.bdate_range(DATA_INICIO, DATA_FIM)
    linhas = []

    for obra, equipes in OBRAS.items():
        for dia in dias:
            # A chuva vale para a obra toda no dia
            choveu = rng.random() < CHANCE_CHUVA[dia.month]
            horas_chuva = float(rng.choice([2, 3, 4, 6, 8])) if choveu else 0.0

            for eq in equipes:
                horas_paradas = 0.0
                motivo = ""
                if horas_chuva > 0:
                    horas_paradas, motivo = horas_chuva, "chuva"
                else:
                    chance_quebra = 0.06 if eq["equipe"].startswith(PREFIXOS_MAQUINA_PESADA) else 0.02
                    sorteio = rng.random()
                    if sorteio < chance_quebra:
                        horas_paradas, motivo = float(rng.choice([2, 3, 4, 8])), "quebra de equipamento"
                    elif sorteio < chance_quebra + 0.04:
                        horas_paradas, motivo = float(rng.choice([1, 2, 4])), "falta de material"

                horas_trab = JORNADA_HORAS - horas_paradas
                # Cada dia rende um pouco diferente (cansaço, terreno, frente nova)
                quantidade = eq["prod_hora"] * horas_trab * rng.normal(1.0, 0.10)

                linhas.append({
                    "data": dia.strftime("%Y-%m-%d"),
                    "obra": obra,
                    "frente_servico": eq["frente"],
                    "equipe": eq["equipe"],
                    "encarregado": eq["encarregado"],
                    "servico": eq["servico"],
                    "unidade": eq["unidade"],
                    "quantidade": round(max(quantidade, 0.0), 2),
                    "horas_trabalhadas": horas_trab,
                    "horas_paradas": horas_paradas,
                    "motivo_parada": motivo,
                    "meta_diaria": eq["meta"],
                })

    df = pd.DataFrame(linhas, columns=COLUNAS)
    return inserir_erros(df, rng)


def inserir_erros(df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Coloca erros típicos de digitação em poucas linhas (cerca de 2% da base)."""
    df = df.copy()
    n = len(df)
    sorteadas = rng.choice(n, size=int(n * 0.02), replace=False)
    grupos = np.array_split(sorteadas, 4)

    df.loc[grupos[0], "encarregado"] = ""                       # campo obrigatório vazio
    df.loc[grupos[1], "quantidade"] = -df.loc[grupos[1], "quantidade"]  # sinal trocado
    df.loc[grupos[2], "motivo_parada"] = ""                     # parada sem motivo
    df.loc[grupos[2], "horas_paradas"] = 1.0
    df.loc[grupos[2], "horas_trabalhadas"] = 7.0
    duplicadas = df.loc[grupos[3]]                              # apontamento lançado duas vezes

    df = pd.concat([df, duplicadas]).sort_values(["data", "obra", "equipe"], kind="stable")
    return df.reset_index(drop=True)


def main() -> None:
    configurar_log()
    df = gerar_apontamentos()
    ARQ_APONTAMENTOS.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(ARQ_APONTAMENTOS, index=False, encoding="utf-8")
    logger.info("Base sintética gravada em %s (%d linhas)", ARQ_APONTAMENTOS, len(df))


if __name__ == "__main__":
    main()
