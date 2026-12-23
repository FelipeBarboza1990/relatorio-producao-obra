"""Gera o relatório mensal de produção.

Uso:
    python -m src.gerar_relatorio --mes 2026-11
    python -m src.gerar_relatorio --mes 2026-10 --entrada outro_arquivo.csv --sem-graficos
"""

import argparse
import logging
import time
from pathlib import Path

from src import graficos, kpis
from src.config import ARQ_APONTAMENTOS, DIR_DOCS, DIR_SAIDA, configurar_log
from src.gerar_dados import main as gerar_base
from src.relatorio_excel import gerar_excel
from src.validacao import ler_apontamentos, validar

logger = logging.getLogger(__name__)


def ler_argumentos(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Relatório mensal de produção de obra (Excel + gráficos)")
    parser.add_argument("--mes", required=True, help="mês no formato AAAA-MM, ex.: 2026-11")
    parser.add_argument("--entrada", type=Path, default=ARQ_APONTAMENTOS, help="CSV de apontamentos")
    parser.add_argument("--saida", type=Path, default=DIR_SAIDA, help="pasta do arquivo .xlsx")
    parser.add_argument("--sem-graficos", action="store_true", help="não gera os PNG de docs/")
    return parser.parse_args(argv)


def executar(mes: str, entrada: Path, saida: Path, com_graficos: bool = True) -> Path:
    inicio = time.perf_counter()

    if not entrada.exists() and entrada == ARQ_APONTAMENTOS:
        logger.info("Base sintética não encontrada, gerando...")
        gerar_base()

    bruto = ler_apontamentos(entrada)
    validos, inconsistencias = validar(bruto)
    logger.info("%d linhas lidas: %d válidas, %d inconsistências em %d linhas", len(bruto), len(validos),
                len(inconsistencias), inconsistencias["linha_csv"].nunique())

    df_mes = kpis.filtrar_mes(validos, mes)
    # Inconsistências do mês (linhas sem data também entram, porque não dá para saber o mês)
    datas = inconsistencias["data"].astype(str)
    inc_mes = inconsistencias[datas.str.startswith(mes) | inconsistencias["data"].isna()]

    resumo = kpis.resumo_geral(df_mes)
    por_obra = kpis.resumo_por_obra(df_mes)
    ranking = kpis.ranking_equipes(df_mes)
    paradas = kpis.horas_paradas_por_motivo(df_mes)
    curva = kpis.curva_semanal(df_mes)

    arquivo = gerar_excel(saida / f"relatorio_producao_{mes}.xlsx", mes, df_mes, resumo, por_obra, ranking,
                          paradas, curva, inc_mes)
    logger.info("Excel gerado: %s", arquivo)

    if com_graficos:
        graficos.imagem_resumo(resumo, ranking, mes, len(inc_mes), DIR_DOCS / "01_resumo_excel.png")
        graficos.grafico_ranking(ranking, mes, DIR_DOCS / "02_aderencia_equipes.png")
        graficos.grafico_curva_semanal(curva, mes, DIR_DOCS / "03_curva_semanal.png")
        graficos.grafico_paradas_por_mes(validos, DIR_DOCS / "04_horas_paradas_por_mes.png")
        logger.info("Gráficos gravados em %s", DIR_DOCS)

    logger.info(
        "Mês %s: %d apontamentos, aderência média %.1f%%, %.1f%% das horas paradas, %d inconsistências no mês",
        mes, resumo["apontamentos"], resumo["aderencia_media"] * 100, resumo["pct_horas_paradas"] * 100,
        len(inc_mes),
    )
    logger.info("Tempo total: %.2f s", time.perf_counter() - inicio)
    return arquivo


def main(argv=None) -> None:
    configurar_log()
    args = ler_argumentos(argv)
    executar(args.mes, args.entrada, args.saida, com_graficos=not args.sem_graficos)


if __name__ == "__main__":
    main()
