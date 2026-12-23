import pandas as pd
import pytest

from src.config import COLUNAS
from src.validacao import ler_apontamentos, validar


def apontamento(**mudancas) -> dict:
    base = {
        "data": "2026-11-03", "obra": "Obra A", "frente_servico": "Frente 1", "equipe": "TER-01",
        "encarregado": "Carlos", "servico": "Escavação", "unidade": "m³", "quantidade": 400.0,
        "horas_trabalhadas": 8.0, "horas_paradas": 0.0, "motivo_parada": "", "meta_diaria": 480.0,
    }
    base.update(mudancas)
    return base


def gravar_csv(tmp_path, linhas) -> pd.DataFrame:
    caminho = tmp_path / "apontamentos.csv"
    pd.DataFrame(linhas, columns=COLUNAS).to_csv(caminho, index=False)
    return ler_apontamentos(caminho)


def test_linhas_corretas_passam_sem_inconsistencia(tmp_path):
    df = gravar_csv(tmp_path, [
        apontamento(),
        apontamento(equipe="TER-02", horas_trabalhadas=5.0, horas_paradas=3.0, motivo_parada="chuva"),
    ])
    validos, inconsistencias = validar(df)
    assert len(validos) == 2
    assert inconsistencias.empty
    assert pd.api.types.is_datetime64_any_dtype(validos["data"])


def test_campo_vazio_aponta_qual_campo_e_a_linha_do_csv(tmp_path):
    df = gravar_csv(tmp_path, [apontamento(), apontamento(equipe="TER-02", encarregado="", quantidade=None)])
    validos, inconsistencias = validar(df)
    assert list(validos["equipe"]) == ["TER-01"]
    assert inconsistencias.loc[0, "regra"] == "campo obrigatório vazio"
    assert inconsistencias.loc[0, "detalhe"] == "encarregado, quantidade"
    # cabeçalho é a linha 1, então a segunda linha de dados é a linha 3
    assert inconsistencias.loc[0, "linha_csv"] == 3


def test_quantidade_negativa_e_parada_sem_motivo(tmp_path):
    df = gravar_csv(tmp_path, [
        apontamento(quantidade=-10.0),
        apontamento(equipe="TER-02", horas_trabalhadas=6.0, horas_paradas=2.0, motivo_parada=""),
        apontamento(equipe="TER-03", horas_paradas=2.0, motivo_parada="greve"),
    ])
    validos, inconsistencias = validar(df)
    assert validos.empty
    assert list(inconsistencias["regra"]) == ["quantidade negativa", "parada sem motivo", "motivo desconhecido"]


def test_horas_acima_de_24_no_dia(tmp_path):
    df = gravar_csv(tmp_path, [apontamento(horas_trabalhadas=20.0, horas_paradas=6.0, motivo_parada="chuva")])
    _, inconsistencias = validar(df)
    assert list(inconsistencias["regra"]) == ["horas inválidas"]


def test_duplicado_mantem_a_primeira_ocorrencia(tmp_path):
    df = gravar_csv(tmp_path, [apontamento(), apontamento(quantidade=410.0), apontamento(data="2026-11-04")])
    validos, inconsistencias = validar(df)
    assert len(validos) == 2
    assert validos.loc[0, "quantidade"] == 400.0
    assert list(inconsistencias["regra"]) == ["apontamento duplicado"]
    assert inconsistencias.loc[0, "linha_csv"] == 3


def test_linha_com_dois_erros_aparece_duas_vezes_mas_sai_uma_vez(tmp_path):
    df = gravar_csv(tmp_path, [apontamento(encarregado="", quantidade=-5.0), apontamento(equipe="TER-02")])
    validos, inconsistencias = validar(df)
    assert len(validos) == 1
    assert len(inconsistencias) == 2
    assert inconsistencias["linha_csv"].nunique() == 1


def test_arquivo_sem_coluna_obrigatoria(tmp_path):
    caminho = tmp_path / "ruim.csv"
    pd.DataFrame([apontamento()]).drop(columns=["meta_diaria"]).to_csv(caminho, index=False)
    with pytest.raises(ValueError, match="meta_diaria"):
        ler_apontamentos(caminho)
