"""Configurações do projeto: caminhos, obras e equipes da base sintética."""

import logging
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DIR_RAW = RAIZ / "data" / "raw"
DIR_SAIDA = RAIZ / "saida"
DIR_DOCS = RAIZ / "docs"

ARQ_APONTAMENTOS = DIR_RAW / "apontamentos.csv"

# Semente fixa: rodar o gerador de novo produz exatamente o mesmo arquivo
SEMENTE = 42
DATA_INICIO = "2026-06-01"
DATA_FIM = "2026-11-30"

MOTIVOS_PARADA = ["chuva", "falta de material", "quebra de equipamento"]

COLUNAS = [
    "data",
    "obra",
    "frente_servico",
    "equipe",
    "encarregado",
    "servico",
    "unidade",
    "quantidade",
    "horas_trabalhadas",
    "horas_paradas",
    "motivo_parada",
    "meta_diaria",
]

# Campos que todo apontamento precisa ter preenchidos
CAMPOS_OBRIGATORIOS = [
    "data",
    "obra",
    "frente_servico",
    "equipe",
    "encarregado",
    "servico",
    "unidade",
    "quantidade",
    "horas_trabalhadas",
    "meta_diaria",
]

# Chave de um apontamento: a mesma equipe não aponta o mesmo serviço duas vezes no dia
CHAVE_APONTAMENTO = ["data", "obra", "equipe", "servico"]

# Obras fictícias. Cada equipe tem serviço, unidade, meta diária (jornada de 8 h)
# e produtividade média por hora trabalhada.
OBRAS = {
    "Pavimentação Estrada Vicinal": [
        {"frente": "Terraplenagem km 0-4", "equipe": "TER-01", "encarregado": "Carlos Souza",
         "servico": "Escavação e carga", "unidade": "m³", "meta": 480.0, "prod_hora": 62.0},
        {"frente": "Terraplenagem km 0-4", "equipe": "TER-02", "encarregado": "Marcos Lima",
         "servico": "Compactação de aterro", "unidade": "m³", "meta": 400.0, "prod_hora": 49.0},
        {"frente": "Pavimento km 0-2", "equipe": "PAV-01", "encarregado": "José Pereira",
         "servico": "Aplicação de CBUQ", "unidade": "t", "meta": 180.0, "prod_hora": 23.5},
        {"frente": "Drenagem", "equipe": "DRE-01", "encarregado": "Antônio Reis",
         "servico": "Assentamento de tubo", "unidade": "m", "meta": 40.0, "prod_hora": 4.6},
    ],
    "Loteamento Jardim Esperança": [
        {"frente": "Quadras 1-6", "equipe": "TER-03", "encarregado": "Paulo Santos",
         "servico": "Regularização de subleito", "unidade": "m²", "meta": 1200.0, "prod_hora": 155.0},
        {"frente": "Quadras 1-6", "equipe": "MEI-01", "encarregado": "Roberto Alves",
         "servico": "Assentamento de meio-fio", "unidade": "m", "meta": 120.0, "prod_hora": 14.0},
        {"frente": "Rede de esgoto", "equipe": "DRE-02", "encarregado": "Luiz Ferreira",
         "servico": "Escavação de vala", "unidade": "m³", "meta": 90.0, "prod_hora": 11.8},
    ],
    "Galpão Logístico Queimados": [
        {"frente": "Fundação", "equipe": "EST-01", "encarregado": "Ricardo Gomes",
         "servico": "Concretagem de sapata", "unidade": "m³", "meta": 36.0, "prod_hora": 4.3},
        {"frente": "Piso industrial", "equipe": "PIS-01", "encarregado": "Fábio Costa",
         "servico": "Execução de piso", "unidade": "m²", "meta": 350.0, "prod_hora": 45.0},
        {"frente": "Pátio externo", "equipe": "PAV-02", "encarregado": "Sérgio Martins",
         "servico": "Aplicação de CBUQ", "unidade": "t", "meta": 120.0, "prod_hora": 15.2},
    ],
}


def configurar_log() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    logging.getLogger("matplotlib").setLevel(logging.WARNING)
