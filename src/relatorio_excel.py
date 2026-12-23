"""Monta o relatório mensal em Excel com openpyxl: resumo, uma aba por obra e inconsistências."""

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule, DataBarRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

AZUL = "1F4E78"
CINZA = "F2F2F2"
VERDE = "C6EFCE"
VERMELHO = "FFC7CE"

FONTE_CABECALHO = Font(bold=True, color="FFFFFF")
FUNDO_CABECALHO = PatternFill("solid", fgColor=AZUL)
FUNDO_KPI = PatternFill("solid", fgColor=CINZA)
BORDA = Border(bottom=Side(style="thin", color="BFBFBF"))

FMT_PCT = "0.0%"
FMT_NUM = "#,##0.0"
FMT_INT = "#,##0"
FMT_DATA = "DD/MM/YYYY"

# Nome bonito e formato numérico de cada coluna usada nas tabelas
COLUNAS_EXCEL = {
    "posicao": ("Pos.", FMT_INT),
    "obra": ("Obra", None),
    "equipe": ("Equipe", None),
    "encarregado": ("Encarregado", None),
    "frente_servico": ("Frente de serviço", None),
    "servico": ("Serviço", None),
    "unidade": ("Unid.", None),
    "dias": ("Dias", FMT_INT),
    "data": ("Data", FMT_DATA),
    "semana": ("Semana (seg)", FMT_DATA),
    "quantidade": ("Quantidade", FMT_NUM),
    "meta_total": ("Meta no mês", FMT_NUM),
    "meta_diaria": ("Meta diária", FMT_NUM),
    "horas_trabalhadas": ("Horas trab.", FMT_NUM),
    "horas_paradas": ("Horas paradas", FMT_NUM),
    "motivo_parada": ("Motivo da parada", None),
    "dias_meta_batida": ("Dias c/ meta", FMT_INT),
    "produtividade_hora": ("Unid./h", "#,##0.00"),
    "aderencia": ("Aderência", FMT_PCT),
    "aderencia_media": ("Aderência média", FMT_PCT),
    "pct_horas_paradas": ("% horas paradas", FMT_PCT),
    "apontamentos": ("Apontamentos", FMT_INT),
    "linha_csv": ("Linha no CSV", FMT_INT),
    "regra": ("Regra", None),
    "detalhe": ("Detalhe", None),
    "chuva": ("Chuva (h)", FMT_NUM),
    "falta de material": ("Falta de material (h)", FMT_NUM),
    "quebra de equipamento": ("Quebra de equip. (h)", FMT_NUM),
    "total": ("Total (h)", FMT_NUM),
}


def escrever_tabela(ws: Worksheet, df: pd.DataFrame, linha: int, coluna: int = 1) -> tuple[int, int]:
    """Escreve o DataFrame com cabeçalho formatado. Devolve (última linha, última coluna)."""
    for j, nome in enumerate(df.columns):
        titulo, _ = COLUNAS_EXCEL.get(nome, (nome, None))
        celula = ws.cell(row=linha, column=coluna + j, value=titulo)
        celula.font = FONTE_CABECALHO
        celula.fill = FUNDO_CABECALHO
        celula.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for i, registro in enumerate(df.itertuples(index=False), start=1):
        for j, valor in enumerate(registro):
            if isinstance(valor, pd.Timestamp):
                valor = valor.to_pydatetime()
            celula = ws.cell(row=linha + i, column=coluna + j, value=valor)
            _, formato = COLUNAS_EXCEL.get(df.columns[j], (None, None))
            if formato:
                celula.number_format = formato
            celula.border = BORDA
    return linha + len(df), coluna + len(df.columns) - 1


def letra_da_coluna(df: pd.DataFrame, nome: str, coluna_inicial: int = 1) -> str:
    return get_column_letter(coluna_inicial + list(df.columns).index(nome))


def ajustar_larguras(ws: Worksheet, larguras: dict[str, float]) -> None:
    for letra, largura in larguras.items():
        ws.column_dimensions[letra].width = largura


def nome_aba(obra: str) -> str:
    """O Excel aceita no máximo 31 caracteres no nome da aba."""
    return obra[:31]


def aba_resumo(wb: Workbook, mes: str, kpis: dict, por_obra: pd.DataFrame, ranking: pd.DataFrame,
               paradas: pd.DataFrame, curva: pd.DataFrame, n_inconsistencias: int) -> None:
    ws = wb.active
    ws.title = "Resumo"
    ws["A1"] = f"Relatório de produção - {mes}"
    ws["A1"].font = Font(bold=True, size=16, color=AZUL)
    ws["A2"] = "Base sintética gerada por src/gerar_dados.py (não são dados de empresa real)"
    ws["A2"].font = Font(italic=True, color="7F7F7F")

    # Bloco de indicadores
    cartoes = [
        ("Apontamentos válidos", kpis["apontamentos"], FMT_INT),
        ("Obras / equipes", f'{kpis["obras"]} / {kpis["equipes"]}', None),
        ("Dias úteis apontados", kpis["dias_uteis"], FMT_INT),
        ("Horas trabalhadas", kpis["horas_trabalhadas"], FMT_NUM),
        ("Horas paradas", kpis["horas_paradas"], FMT_NUM),
        ("% horas paradas", kpis["pct_horas_paradas"], FMT_PCT),
        ("Aderência média à meta", kpis["aderencia_media"], FMT_PCT),
        ("Apontamentos com meta batida", kpis["pct_dias_meta_batida"], FMT_PCT),
        ("Inconsistências no mês", n_inconsistencias, FMT_INT),
    ]
    for i, (rotulo, valor, formato) in enumerate(cartoes, start=4):
        ws.cell(row=i, column=1, value=rotulo).fill = FUNDO_KPI
        celula = ws.cell(row=i, column=2, value=valor)
        celula.fill = FUNDO_KPI
        celula.font = Font(bold=True, size=12)
        celula.alignment = Alignment(horizontal="right")
        if formato:
            celula.number_format = formato
    ws["A3"] = "Indicadores do mês"
    ws["A3"].font = Font(bold=True, color=AZUL)

    # Resumo por obra, ao lado dos indicadores
    ws["D3"] = "Por obra"
    ws["D3"].font = Font(bold=True, color=AZUL)
    fim, _ = escrever_tabela(ws, por_obra, linha=4, coluna=4)
    col = letra_da_coluna(por_obra, "aderencia_media", 4)
    ws.conditional_formatting.add(f"{col}5:{col}{fim}", _escala_aderencia())

    # Ranking de equipes
    linha = 15
    ws.cell(row=linha, column=1, value="Ranking de equipes por aderência à meta").font = Font(bold=True, color=AZUL)
    tabela_rank = ranking[["posicao", "equipe", "encarregado", "obra", "servico", "unidade", "dias",
                           "quantidade", "produtividade_hora", "dias_meta_batida", "horas_paradas", "aderencia"]]
    fim_rank, _ = escrever_tabela(ws, tabela_rank, linha=linha + 1)
    col = letra_da_coluna(tabela_rank, "aderencia")
    ws.conditional_formatting.add(f"{col}{linha + 2}:{col}{fim_rank}", _escala_aderencia())
    col = letra_da_coluna(tabela_rank, "horas_paradas")
    ws.conditional_formatting.add(
        f"{col}{linha + 2}:{col}{fim_rank}", DataBarRule(start_type="min", end_type="max", color="F4B183")
    )

    # Horas paradas por motivo + gráfico de barras empilhadas
    linha = fim_rank + 3
    ws.cell(row=linha, column=1, value="Horas paradas por motivo").font = Font(bold=True, color=AZUL)
    fim_par, ult_col = escrever_tabela(ws, paradas, linha=linha + 1)
    grafico = BarChart()
    grafico.type = "bar"
    grafico.grouping = "stacked"
    grafico.overlap = 100
    grafico.title = "Horas paradas por motivo"
    grafico.y_axis.title = "horas"
    # Sem a linha "Total" e sem a coluna "total"
    dados = Reference(ws, min_col=2, max_col=ult_col - 1, min_row=linha + 1, max_row=fim_par - 1)
    categorias = Reference(ws, min_col=1, min_row=linha + 2, max_row=fim_par - 1)
    grafico.add_data(dados, titles_from_data=True)
    grafico.set_categories(categorias)
    grafico.height, grafico.width = 7.5, 16
    ws.add_chart(grafico, "N3")

    # Curva semanal + gráfico de linhas
    linha = fim_par + 3
    ws.cell(row=linha, column=1, value="Curva semanal de aderência à meta").font = Font(bold=True, color=AZUL)
    fim_cur, ult_col = escrever_tabela(ws, curva, linha=linha + 1)
    for c in range(2, ult_col + 1):
        for r in range(linha + 2, fim_cur + 1):
            ws.cell(row=r, column=c).number_format = FMT_PCT
    ws.conditional_formatting.add(
        f"B{linha + 2}:{get_column_letter(ult_col)}{fim_cur}", _escala_aderencia()
    )
    grafico = LineChart()
    grafico.title = "Aderência semanal à meta"
    grafico.y_axis.number_format = "0%"
    grafico.y_axis.title = "aderência"
    dados = Reference(ws, min_col=2, max_col=ult_col, min_row=linha + 1, max_row=fim_cur)
    categorias = Reference(ws, min_col=1, min_row=linha + 2, max_row=fim_cur)
    grafico.add_data(dados, titles_from_data=True)
    grafico.set_categories(categorias)
    grafico.x_axis.number_format = "dd/mm"
    grafico.height, grafico.width = 7.5, 16
    ws.add_chart(grafico, "N19")

    ajustar_larguras(ws, {"A": 30, "B": 16, "C": 18, "D": 28, "E": 22, "F": 12, "G": 12, "H": 12,
                          "I": 12, "J": 11, "K": 13, "L": 11})


def _escala_aderencia() -> ColorScaleRule:
    """Vermelho abaixo de 80% da meta, amarelo perto de 95%, verde a partir de 110%."""
    return ColorScaleRule(start_type="num", start_value=0.8, start_color="F8696B",
                          mid_type="num", mid_value=0.95, mid_color="FFEB84",
                          end_type="num", end_value=1.1, end_color="63BE7B")


def aba_obra(wb: Workbook, obra: str, df_obra: pd.DataFrame) -> None:
    ws = wb.create_sheet(nome_aba(obra))
    ws["A1"] = obra
    ws["A1"].font = Font(bold=True, size=14, color=AZUL)
    tabela = df_obra[["data", "frente_servico", "equipe", "encarregado", "servico", "unidade", "quantidade",
                      "meta_diaria", "aderencia", "horas_trabalhadas", "horas_paradas", "motivo_parada"]]
    tabela = tabela.sort_values(["data", "equipe"])
    fim, ult_col = escrever_tabela(ws, tabela, linha=3)
    col = letra_da_coluna(tabela, "aderencia")
    faixa = f"{col}4:{col}{fim}"
    ws.conditional_formatting.add(faixa, CellIsRule(operator="lessThan", formula=["0.8"],
                                                    fill=PatternFill("solid", fgColor=VERMELHO)))
    ws.conditional_formatting.add(faixa, CellIsRule(operator="greaterThanOrEqual", formula=["1"],
                                                    fill=PatternFill("solid", fgColor=VERDE)))
    ws.freeze_panes = "B4"
    ws.auto_filter.ref = f"A3:{get_column_letter(ult_col)}{fim}"
    ajustar_larguras(ws, {"A": 12, "B": 22, "C": 9, "D": 16, "E": 26, "F": 7, "G": 12, "H": 11,
                          "I": 11, "J": 11, "K": 13, "L": 22})


def aba_inconsistencias(wb: Workbook, inconsistencias: pd.DataFrame) -> None:
    ws = wb.create_sheet("Inconsistências")
    ws["A1"] = f"Inconsistências encontradas: {len(inconsistencias)} (linhas fora dos KPIs)"
    ws["A1"].font = Font(bold=True, size=14, color="C00000")
    if inconsistencias.empty:
        ws["A3"] = "Nenhuma inconsistência no mês."
        return
    fim, ult_col = escrever_tabela(ws, inconsistencias, linha=3)
    ws.freeze_panes = "A4"
    ws.auto_filter.ref = f"A3:{get_column_letter(ult_col)}{fim}"
    ajustar_larguras(ws, {"A": 12, "B": 26, "C": 38, "D": 12, "E": 30, "F": 10, "G": 26})


def gerar_excel(caminho: Path, mes: str, df_mes: pd.DataFrame, kpis: dict, por_obra: pd.DataFrame,
                ranking: pd.DataFrame, paradas: pd.DataFrame, curva: pd.DataFrame,
                inconsistencias: pd.DataFrame) -> Path:
    wb = Workbook()
    aba_resumo(wb, mes, kpis, por_obra, ranking, paradas, curva, len(inconsistencias))
    for obra in sorted(df_mes["obra"].unique()):
        aba_obra(wb, obra, df_mes[df_mes["obra"] == obra])
    aba_inconsistencias(wb, inconsistencias)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    wb.save(caminho)
    return caminho
