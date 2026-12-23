"""Validação dos apontamentos: separa as linhas boas das inconsistentes."""

import pandas as pd

from src.config import CAMPOS_OBRIGATORIOS, CHAVE_APONTAMENTO, COLUNAS, MOTIVOS_PARADA

COLUNAS_INCONSISTENCIA = ["linha_csv", "regra", "detalhe", "data", "obra", "equipe", "servico"]


def ler_apontamentos(caminho) -> pd.DataFrame:
    """Lê o CSV de apontamentos. Texto vazio vira string vazia, número vazio vira NaN."""
    df = pd.read_csv(caminho, dtype={"motivo_parada": str, "encarregado": str}, keep_default_na=True)
    faltando = set(COLUNAS) - set(df.columns)
    if faltando:
        raise ValueError(f"Colunas ausentes no arquivo: {sorted(faltando)}")
    for col in ["obra", "frente_servico", "equipe", "encarregado", "servico", "unidade", "motivo_parada"]:
        df[col] = df[col].fillna("").astype(str).str.strip()
    # Número da linha no CSV (linha 1 é o cabeçalho), para o encarregado achar o erro
    df["linha_csv"] = df.index + 2
    return df


def _registrar(df: pd.DataFrame, mascara: pd.Series, regra: str, detalhe: pd.Series | str) -> pd.DataFrame:
    achados = df.loc[mascara, ["linha_csv", "data", "obra", "equipe", "servico"]].copy()
    achados["regra"] = regra
    achados["detalhe"] = detalhe[mascara] if isinstance(detalhe, pd.Series) else detalhe
    return achados


def validar(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Aplica as regras e devolve (apontamentos válidos, inconsistências).

    Uma linha com qualquer inconsistência fica fora dos KPIs, mas aparece na aba de
    inconsistências com o número da linha no CSV.
    """
    achados = []

    vazios = df[CAMPOS_OBRIGATORIOS].isna() | (df[CAMPOS_OBRIGATORIOS].astype(str) == "")
    detalhe_vazio = vazios.apply(lambda linha: ", ".join(linha.index[linha]), axis=1)
    achados.append(_registrar(df, vazios.any(axis=1), "campo obrigatório vazio", detalhe_vazio))

    negativa = df["quantidade"] < 0
    achados.append(_registrar(df, negativa, "quantidade negativa", "quantidade = " + df["quantidade"].astype(str)))

    horas_ruins = (df["horas_trabalhadas"] < 0) | (df["horas_paradas"] < 0) | (
        df["horas_trabalhadas"] + df["horas_paradas"] > 24
    )
    achados.append(_registrar(df, horas_ruins, "horas inválidas", "horas negativas ou mais de 24 h no dia"))

    sem_motivo = (df["horas_paradas"] > 0) & (df["motivo_parada"] == "")
    achados.append(_registrar(df, sem_motivo, "parada sem motivo", "horas_paradas = " + df["horas_paradas"].astype(str)))

    motivo_desconhecido = (df["motivo_parada"] != "") & ~df["motivo_parada"].isin(MOTIVOS_PARADA)
    achados.append(_registrar(df, motivo_desconhecido, "motivo desconhecido", "motivo = " + df["motivo_parada"]))

    # A primeira ocorrência fica; as repetições são marcadas
    duplicado = df.duplicated(subset=CHAVE_APONTAMENTO, keep="first")
    achados.append(_registrar(df, duplicado, "apontamento duplicado", "mesma data, obra, equipe e serviço"))

    inconsistencias = pd.concat(achados, ignore_index=True)[COLUNAS_INCONSISTENCIA]
    inconsistencias = inconsistencias.sort_values(["linha_csv", "regra"]).reset_index(drop=True)

    validos = df[~df["linha_csv"].isin(inconsistencias["linha_csv"])].copy()
    validos["data"] = pd.to_datetime(validos["data"])
    return validos.reset_index(drop=True), inconsistencias
