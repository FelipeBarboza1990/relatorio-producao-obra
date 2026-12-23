import pandas as pd
import pytest

from src import kpis
from src.gerar_dados import gerar_apontamentos


@pytest.fixture
def df_mes() -> pd.DataFrame:
    """Duas equipes, três dias, números escolhidos para a conta fechar de cabeça."""
    linhas = [
        # data, obra, equipe, quantidade, h trab, h paradas, motivo, meta
        ("2026-11-02", "Obra A", "E1", 100.0, 8.0, 0.0, "", 100.0),
        ("2026-11-03", "Obra A", "E1", 50.0, 4.0, 4.0, "chuva", 100.0),
        ("2026-11-09", "Obra A", "E1", 120.0, 8.0, 0.0, "", 100.0),
        ("2026-11-02", "Obra B", "E2", 20.0, 6.0, 2.0, "quebra de equipamento", 40.0),
        ("2026-11-03", "Obra B", "E2", 40.0, 8.0, 0.0, "", 40.0),
        ("2026-11-09", "Obra B", "E2", 30.0, 7.0, 1.0, "falta de material", 40.0),
        ("2026-10-30", "Obra B", "E2", 999.0, 8.0, 0.0, "", 40.0),  # outro mês
    ]
    df = pd.DataFrame(linhas, columns=["data", "obra", "equipe", "quantidade", "horas_trabalhadas",
                                       "horas_paradas", "motivo_parada", "meta_diaria"])
    df["data"] = pd.to_datetime(df["data"])
    df["encarregado"] = df["equipe"].map({"E1": "Ana", "E2": "Bruno"})
    df["servico"] = df["equipe"].map({"E1": "Escavação", "E2": "Meio-fio"})
    df["unidade"] = df["equipe"].map({"E1": "m³", "E2": "m"})
    return kpis.filtrar_mes(df, "2026-11")


def test_filtrar_mes_e_aderencia_por_apontamento(df_mes):
    assert len(df_mes) == 6
    assert df_mes["aderencia"].tolist() == pytest.approx([1.0, 0.5, 1.2, 0.5, 1.0, 0.75])


def test_filtrar_mes_sem_dados():
    df = pd.DataFrame({"data": pd.to_datetime(["2026-10-01"]), "quantidade": [1.0], "meta_diaria": [1.0]})
    with pytest.raises(ValueError, match="2026-11"):
        kpis.filtrar_mes(df, "2026-11")


def test_resumo_geral(df_mes):
    r = kpis.resumo_geral(df_mes)
    assert r["apontamentos"] == 6
    assert r["horas_trabalhadas"] == 41.0
    assert r["horas_paradas"] == 7.0
    assert r["pct_horas_paradas"] == pytest.approx(7 / 48)
    assert r["aderencia_media"] == pytest.approx((1.0 + 0.5 + 1.2 + 0.5 + 1.0 + 0.75) / 6)
    assert r["pct_dias_meta_batida"] == pytest.approx(3 / 6)


def test_ranking_produtividade_e_aderencia(df_mes):
    ranking = kpis.ranking_equipes(df_mes)
    assert ranking["equipe"].tolist() == ["E1", "E2"]
    assert ranking["posicao"].tolist() == [1, 2]
    e1 = ranking.iloc[0]
    assert e1["produtividade_hora"] == pytest.approx(270 / 20)
    assert e1["aderencia"] == pytest.approx(270 / 300)
    assert e1["dias_meta_batida"] == 2
    e2 = ranking.iloc[1]
    assert e2["produtividade_hora"] == pytest.approx(90 / 21)
    assert e2["aderencia"] == pytest.approx(90 / 120)


def test_horas_paradas_por_motivo(df_mes):
    tabela = kpis.horas_paradas_por_motivo(df_mes).set_index("obra")
    assert tabela.loc["Obra A", "chuva"] == 4.0
    assert tabela.loc["Obra A", "quebra de equipamento"] == 0.0
    assert tabela.loc["Obra B", "falta de material"] == 1.0
    assert tabela.loc["Total", "total"] == 7.0


def test_curva_semanal(df_mes):
    curva = kpis.curva_semanal(df_mes)
    assert curva["semana"].dt.strftime("%Y-%m-%d").tolist() == ["2026-11-02", "2026-11-09"]
    assert curva.loc[0, "Obra A"] == pytest.approx(0.75)
    assert curva.loc[0, "Geral"] == pytest.approx((1.0 + 0.5 + 0.5 + 1.0) / 4)
    assert curva.loc[1, "Geral"] == pytest.approx((1.2 + 0.75) / 2)


def test_gerador_e_reprodutivel_e_tem_chuva_e_erros():
    a = gerar_apontamentos(semente=7)
    b = gerar_apontamentos(semente=7)
    pd.testing.assert_frame_equal(a, b)
    assert {"chuva", "falta de material", "quebra de equipamento"} <= set(a["motivo_parada"])
    assert (a["quantidade"] < 0).any()
    assert a.duplicated(subset=["data", "obra", "equipe", "servico"]).any()
