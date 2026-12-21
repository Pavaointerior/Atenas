"""Quem pode ler e gravar o quê: regra única das ferramentas de arquivo."""

import posixpath

from atenaspy.nucleo import anexos_agente


def _limpo(caminho):
    texto = str(caminho or "").strip().replace("\\", "/").lstrip("/")
    return posixpath.normpath(texto or ".")


def liberado(caminho, projetos, escrita=False):
    """anexos/ abre só para leitura; 'raiz' libera o app todo; fora disso, só
    workspace/<projeto>/. Agente sem projeto não enxerga nada (só os anexos)."""
    texto = _limpo(caminho)
    if not escrita and anexos_agente.em_anexos(texto):
        return True
    projetos = list(projetos or ())
    if "raiz" in projetos:
        return True
    return any(texto == "workspace/" + p or texto.startswith("workspace/" + p + "/")
               for p in projetos)


def exigir(caminho, projetos, escrita=False):
    if not liberado(caminho, projetos, escrita):
        raise ValueError("fora dos projetos do agente: " + str(caminho))
