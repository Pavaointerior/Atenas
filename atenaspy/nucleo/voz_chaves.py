"""Várias chaves de voz em rodízio: quando uma bate na cota, entra a próxima.

Em `dados/segredos.json`, "voz" é a chave em uso (o resto do app continua
lendo só ela) e "voz_chaves" é a fila. Cadastro antigo, só com "voz", vale
como fila de uma chave.
"""

import logging
import re
import threading

from atenaspy.nucleo import config

logger = logging.getLogger(__name__)

ATIVA = "voz"
FILA = "voz_chaves"
COTA = re.compile(r"429|quota|resource.?exhausted|rate.?limit|exceeded|too many requests", re.I)
_LOCK = threading.RLock()


def _fila(segredos):
    fila = [c for c in segredos.get(FILA) or [] if c]
    ativa = segredos.get(ATIVA)
    if ativa and ativa not in fila:
        fila.insert(0, ativa)
    return fila


def _gravar(pasta, segredos, fila, ativa):
    segredos[FILA], segredos[ATIVA] = fila, ativa
    config.gravar_segredos(pasta, segredos)


def guardar(pasta, nova):
    """Põe a chave na fila (sem repetir) e passa a usá-la."""
    with _LOCK:
        segredos = config.ler_segredos(pasta)
        fila = _fila(segredos)
        if nova not in fila:
            fila.append(nova)
        _gravar(pasta, segredos, fila, nova)


def apagar(pasta, numero):
    with _LOCK:
        segredos = config.ler_segredos(pasta)
        fila = _fila(segredos)
        if not 0 <= numero < len(fila):
            raise ValueError("chave inexistente")
        saiu = fila.pop(numero)
        ativa = segredos.get(ATIVA)
        if ativa == saiu:
            ativa = fila[numero % len(fila)] if fila else ""
        _gravar(pasta, segredos, fila, ativa)


def publico(pasta):
    """A fila mascarada, para a tela."""
    segredos = config.ler_segredos(pasta)
    return [{"chave": config.mascarar(c), "ativa": c == segredos.get(ATIVA)}
            for c in _fila(segredos)]


def total(pasta):
    return len(_fila(config.ler_segredos(pasta)))


def vale_trocar(pasta, erro, gasta, trocas):
    """Se o erro é de cota e ainda há chave a tentar, troca e devolve True."""
    with _LOCK:
        segredos = config.ler_segredos(pasta)
        fila = _fila(segredos)
        if trocas >= len(fila) - 1 or not COTA.search(str(erro or "")):
            return False
        if segredos.get(ATIVA) == gasta:  # senão outra ligação já trocou
            proxima = fila[(fila.index(gasta) + 1) % len(fila)]
            _gravar(pasta, segredos, fila, proxima)
            logger.warning("voz: cota esgotada, passei para a proxima chave")
        return True


def tentar(pasta, acao):
    """Roda `acao`; se der erro de cota, repete com a chave seguinte."""
    trocas = 0
    while True:
        gasta = config.ler_segredos(pasta).get(ATIVA)
        try:
            return acao()
        except Exception as erro:  # noqa: BLE001 - só o erro de cota é tratado
            if not vale_trocar(pasta, erro, gasta, trocas):
                raise
            trocas += 1
