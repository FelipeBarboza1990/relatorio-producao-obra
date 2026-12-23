"""Cálculo dos KPIs de produção a partir dos apontamentos válidos.

Aderência à meta de um apontamento = quantidade / meta diária. Como cada equipe faz
um serviço com unidade própria (m³, m², t, m), não se somam quantidades de equipes
diferentes: nos totais por obra ou semana usa-se a média das aderências.
"""

import pandas as pd

from src.config import MOTIVOS_PARADA


def filtrar_mes(df: pd.DataFrame, mes: str) -> pd.DataFrame:
    """Mantém só os apontamentos do mês no formato 'AAAA-MM'."""
    periodo = pd.Period(mes, freq="M")
    filtrado = df[df["data"].dt.to_period("M") == periodo].copy()
    if filtrado.empty:
        raise ValueError(f"Nenhum apontamento válido em {mes}")
    filtrado["aderencia"] = filtrado["quantidade"] / filtrado["meta_diaria"]
    return filtrado


def resumo_geral(df: pd.DataFrame) -> dict:
    horas_trab = df["horas_trabalhadas"].sum()
    horas_par = df["horas_paradas"].sum()
    return {
        "apontamentos": int(len(df)),
        "obras": int(df["obra"].nunique()),
        "equipes": int(df["equipe"].nunique()),
        "dias_uteis": int(df["data"].nunique()),
        "horas_trabalhadas": float(horas_trab),
        "horas_paradas": float(horas_par),
        "pct_horas_paradas": float(horas_par / (horas_trab + horas_par)),
        "aderencia_media": float(df["aderencia"].mean()),
        "pct_dias_meta_batida": float((df["aderencia"] >= 1).mean()),
    }


def ranking_equipes(df: pd.DataFrame) -> pd.DataFrame:
    """Produtividade e aderência por equipe, da melhor para a pior aderência."""
    tabela = (
        df.groupby(["obra", "equipe", "encarregado", "servico", "unidade"], as_index=False)
        .agg(
            dias=("data", "nunique"),
            quantidade=("quantidade", "sum"),
            meta_total=("meta_diaria", "sum"),
            horas_trabalhadas=("horas_trabalhadas", "sum"),
            horas_paradas=("horas_paradas", "sum"),
            dias_meta_batida=("aderencia", lambda s: int((s >= 1).sum())),
        )
    )
    tabela["produtividade_hora"] = tabela["quantidade"] / tabela["horas_trabalhadas"]
    tabela["aderencia"] = tabela["quantidade"] / tabela["meta_total"]
    tabela = tabela.sort_values("aderencia", ascending=False).reset_index(drop=True)
    tabela.insert(0, "posicao", range(1, len(tabela) + 1))
    return tabela


def horas_paradas_por_motivo(df: pd.DataFrame) -> pd.DataFrame:
    """Horas paradas por obra (linhas) e motivo (colunas), com total."""
    paradas = df[df["horas_paradas"] > 0]
    tabela = paradas.pivot_table(
        index="obra", columns="motivo_parada", values="horas_paradas", aggfunc="sum", fill_value=0.0
    )
    tabela = tabela.reindex(index=sorted(df["obra"].unique()), columns=MOTIVOS_PARADA, fill_value=0.0)
    tabela["total"] = tabela.sum(axis=1)
    tabela.loc["Total"] = tabela.sum()
    tabela.columns.name = None
    return tabela.reset_index().rename(columns={"index": "obra"})


def curva_semanal(df: pd.DataFrame) -> pd.DataFrame:
    """Aderência média por semana (início na segunda-feira) e obra."""
    semanal = df.assign(semana=df["data"].dt.to_period("W-SUN").dt.start_time)
    tabela = semanal.pivot_table(index="semana", columns="obra", values="aderencia", aggfunc="mean")
    tabela["Geral"] = semanal.groupby("semana")["aderencia"].mean()
    tabela.columns.name = None
    return tabela.reset_index()


def resumo_por_obra(df: pd.DataFrame) -> pd.DataFrame:
    tabela = df.groupby("obra", as_index=False).agg(
        apontamentos=("data", "size"),
        horas_trabalhadas=("horas_trabalhadas", "sum"),
        horas_paradas=("horas_paradas", "sum"),
        aderencia_media=("aderencia", "mean"),
    )
    tabela["pct_horas_paradas"] = tabela["horas_paradas"] / (tabela["horas_trabalhadas"] + tabela["horas_paradas"])
    return tabela
