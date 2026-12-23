"""Gráficos PNG para docs/ (os mesmos números do relatório em Excel)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from src.config import MOTIVOS_PARADA  # noqa: E402

CORES_MOTIVO = {"chuva": "#4472C4", "falta de material": "#ED7D31", "quebra de equipamento": "#A5A5A5"}


def _salvar(fig, caminho: Path) -> Path:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(caminho, dpi=120)
    plt.close(fig)
    return caminho


def grafico_ranking(ranking: pd.DataFrame, mes: str, caminho: Path) -> Path:
    dados = ranking.sort_values("aderencia")
    cores = ["#C00000" if a < 0.9 else "#70AD47" if a >= 1 else "#FFC000" for a in dados["aderencia"]]
    fig, ax = plt.subplots(figsize=(9, 5))
    rotulos = dados["equipe"] + " - " + dados["servico"]
    ax.barh(rotulos, dados["aderencia"] * 100, color=cores)
    ax.axvline(100, color="black", linestyle="--", linewidth=1)
    for y, valor in enumerate(dados["aderencia"] * 100):
        ax.text(valor + 0.5, y, f"{valor:.1f}%".replace(".", ","), va="center", fontsize=9)
    ax.set_xlabel("aderência à meta no mês (%)")
    ax.set_title(f"Aderência à meta por equipe - {mes} (base sintética)")
    ax.set_xlim(0, max(115, dados["aderencia"].max() * 100 + 10))
    return _salvar(fig, caminho)


def grafico_paradas_por_mes(df_validos: pd.DataFrame, caminho: Path) -> Path:
    """Horas paradas por mês e motivo nos 6 meses da base: mostra o efeito da chuva."""
    paradas = df_validos[df_validos["horas_paradas"] > 0]
    tabela = paradas.pivot_table(index=paradas["data"].dt.to_period("M"), columns="motivo_parada",
                                 values="horas_paradas", aggfunc="sum", fill_value=0)
    tabela = tabela.reindex(columns=MOTIVOS_PARADA, fill_value=0)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    base = pd.Series(0.0, index=tabela.index)
    rotulos = [p.strftime("%m/%Y") for p in tabela.index]
    for motivo in MOTIVOS_PARADA:
        ax.bar(rotulos, tabela[motivo], bottom=base, label=motivo, color=CORES_MOTIVO[motivo])
        base += tabela[motivo]
    ax.set_ylabel("horas paradas")
    ax.set_title("Horas paradas por motivo, jun a nov/2026 (3 obras, base sintética)")
    ax.legend()
    return _salvar(fig, caminho)


def grafico_curva_semanal(curva: pd.DataFrame, mes: str, caminho: Path) -> Path:
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for coluna in curva.columns[1:]:
        estilo = {"linewidth": 3, "color": "black"} if coluna == "Geral" else {"marker": "o"}
        ax.plot(curva["semana"].dt.strftime("%d/%m"), curva[coluna] * 100, label=coluna, **estilo)
    ax.axhline(100, color="gray", linestyle="--", linewidth=1)
    ax.set_ylabel("aderência média à meta (%)")
    ax.set_xlabel("semana (segunda-feira)")
    ax.set_title(f"Curva semanal de aderência - {mes} (base sintética)")
    ax.legend(fontsize=8)
    return _salvar(fig, caminho)


def _br(valor: float, casas: int = 1) -> str:
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def imagem_resumo(kpis: dict, ranking: pd.DataFrame, mes: str, n_inconsistencias: int, caminho: Path) -> Path:
    """Desenha os indicadores e o ranking da aba Resumo como tabela.

    Não é um print do Excel (o projeto não abre o Excel); é uma imagem montada com os
    mesmos números, para mostrar no README como o resumo fica.
    """
    fig = plt.figure(figsize=(11, 6.2))
    fig.suptitle(f"Relatório de produção - {mes}  |  aba Resumo (base sintética)", fontsize=13,
                 fontweight="bold", color="#1F4E78", x=0.02, ha="left")

    cartoes = [
        ("Apontamentos válidos", _br(kpis["apontamentos"], 0)),
        ("Horas trabalhadas", _br(kpis["horas_trabalhadas"])),
        ("Horas paradas", f'{_br(kpis["horas_paradas"])} ({_br(kpis["pct_horas_paradas"] * 100)}%)'),
        ("Aderência média", f'{_br(kpis["aderencia_media"] * 100)}%'),
        ("Com meta batida", f'{_br(kpis["pct_dias_meta_batida"] * 100)}%'),
        ("Inconsistências", _br(n_inconsistencias, 0)),
    ]
    for i, (rotulo, valor) in enumerate(cartoes):
        ax = fig.add_axes([0.02 + i * 0.163, 0.74, 0.15, 0.13])
        ax.set_facecolor("#F2F2F2")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.text(0.5, 0.68, rotulo, ha="center", fontsize=9, color="#595959", transform=ax.transAxes)
        ax.text(0.5, 0.25, valor, ha="center", fontsize=12, fontweight="bold", transform=ax.transAxes)

    ax = fig.add_axes([0.02, 0.02, 0.96, 0.66])
    ax.axis("off")
    cabecalho = ["Pos.", "Equipe", "Encarregado", "Serviço", "Unid.", "Quantidade", "Unid./h", "Dias c/ meta",
                 "Aderência"]
    linhas = [
        [r.posicao, r.equipe, r.encarregado, r.servico, r.unidade, _br(r.quantidade), _br(r.produtividade_hora, 2),
         f"{r.dias_meta_batida}/{r.dias}", f"{_br(r.aderencia * 100)}%"]
        for r in ranking.itertuples()
    ]
    tabela = ax.table(cellText=linhas, colLabels=cabecalho, loc="upper center", cellLoc="center",
                      colWidths=[0.05, 0.08, 0.14, 0.22, 0.06, 0.11, 0.09, 0.1, 0.1])
    tabela.auto_set_font_size(False)
    tabela.set_fontsize(9)
    tabela.scale(1, 1.45)
    for j in range(len(cabecalho)):
        tabela[0, j].set_facecolor("#1F4E78")
        tabela[0, j].set_text_props(color="white", fontweight="bold")
    for i, r in enumerate(ranking.itertuples(), start=1):
        cor = "#F8696B" if r.aderencia < 0.9 else "#63BE7B" if r.aderencia >= 1 else "#FFEB84"
        tabela[i, len(cabecalho) - 1].set_facecolor(cor)
    return _salvar_sem_ajuste(fig, caminho)


def _salvar_sem_ajuste(fig, caminho: Path) -> Path:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(caminho, dpi=120)
    plt.close(fig)
    return caminho
