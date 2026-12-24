"""Nomes que acordam o app: um por agente, além de "Atenas".

Grava {nome falado: id do agente} na pasta privada; o serviço de escuta relê
o arquivo quando ele muda. Fora do APK não faz nada.
"""

import json
import logging
import os

from atenaspy.modulos import agentes
from atenaspy.nucleo import escuta, voz_por_agente

logger = logging.getLogger(__name__)

ARQUIVO = "atenas_voz_nomes"


def falado(nome):
    """O nome como o reconhecedor escreve: minúsculas, só letras e espaços."""
    limpo = "".join(c if c.isalpha() else " " for c in str(nome or "").lower())
    return " ".join(limpo.split())


def mapa(registros):
    saida = {}
    for registro in registros:
        chave = falado(registro.get("nome"))
        if len(chave) >= 3:
            saida.setdefault(chave, registro["id"])
    return saida


def atualizar():
    try:
        caminho = escuta._caminho(ARQUIVO)
        if not caminho:
            return
        with open(caminho + ".tmp", "w", encoding="utf-8") as arquivo:
            chamaveis = [r for r in agentes.listar() if voz_por_agente.ler(r["id"])["chamar"]]
            json.dump(mapa(chamaveis), arquivo, ensure_ascii=False)
        os.replace(caminho + ".tmp", caminho)
    except Exception:  # a escuta nunca impede salvar um agente  # noqa: BLE001
        logger.exception("escuta: nao atualizei os nomes")
