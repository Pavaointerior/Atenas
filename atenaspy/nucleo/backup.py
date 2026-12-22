"""Cópias de segurança antes de gravar.

Um arquivo salvo com erro de sintaxe pode impedir o app de abrir; sem uma
cópia anterior a interface não teria caminho de volta. Cada arquivo guarda as
últimas LIMITE versões em dados/backups/<mesmo caminho relativo>.
"""

import os
import shutil
import time

from atenaspy.nucleo import caminhos

LIMITE = 20


def _marca():
    agora = time.time()
    data = time.strftime("%Y%m%d-%H%M%S", time.localtime(agora))
    return f"{data}-{int(agora * 1000) % 1000}"


def guardar(alvo, raiz, pasta_backups, limite=LIMITE):
    """Copia `alvo` para backups e poda os antigos. Devolve o caminho da cópia."""
    if not os.path.isfile(alvo):
        return None
    # o workspace pode estar fora da raiz: quem sabe o caminho relativo é caminhos
    relativo = caminhos.relativo(alvo) if raiz == caminhos.raiz() else os.path.relpath(alvo, raiz)
    pasta = os.path.join(pasta_backups, os.path.dirname(relativo))
    os.makedirs(pasta, exist_ok=True)
    nome = f"{_marca()}-{os.path.basename(relativo)}"
    destino = os.path.join(pasta, nome)
    shutil.copy2(alvo, destino)
    sufixo = os.path.basename(relativo)
    antigos = sorted(n for n in os.listdir(pasta) if n.endswith(sufixo))
    for velho in antigos[:-limite]:
        try:
            os.remove(os.path.join(pasta, velho))
        except OSError:
            pass
    return destino


def listar(caminho_relativo, pasta_backups):
    """Nomes das cópias de um arquivo, da mais antiga para a mais nova."""
    pasta = os.path.join(pasta_backups, os.path.dirname(caminho_relativo))
    if not os.path.isdir(pasta):
        return []
    sufixo = os.path.basename(caminho_relativo)
    return sorted(n for n in os.listdir(pasta) if n.endswith(sufixo))


def restaurar(caminho_relativo, nome_copia, alvo, pasta_backups):
    """Volta uma cópia para o lugar. Levanta FileNotFoundError se não existir."""
    if nome_copia not in listar(caminho_relativo, pasta_backups):
        raise FileNotFoundError("copia nao encontrada: " + str(nome_copia))
    origem = os.path.join(pasta_backups, os.path.dirname(caminho_relativo), nome_copia)
    os.makedirs(os.path.dirname(alvo), exist_ok=True)
    shutil.copy2(origem, alvo)
    return alvo
