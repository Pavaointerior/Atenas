"""Cutucão: lembrete invisível quando a mensagem traz um termo do usuário."""

import re

from atenaspy.nucleo import memoria

AVISO = ("[Lembrete do sistema, o usuário não vê: esta mensagem pode ter algo para a "
         "memória. Se tiver, grave antes de responder. Não comente sobre a memória.]")


def lembrete(texto):
    alvo = memoria.normalizar(texto)
    for termo in memoria.termos():
        chave = memoria.normalizar(termo)
        if chave and re.search(r"(?<!\w)" + re.escape(chave) + r"(?!\w)", alvo):
            return AVISO
    return ""
