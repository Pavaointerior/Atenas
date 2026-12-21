"""Ferramenta listar: arquivos e pastas de um diretório do app."""

from atenaspy.modulos.ferramentas import _acesso

NOME = "listar"
CATEGORIA = "Arquivos: leitura"
DESCRICAO = "Lista arquivos e pastas de um diretório do app."
PARAMETROS = {"type": "object", "properties": {
    "dir": {"type": "string", "description": "pasta relativa à raiz; vazio = raiz"}},
    "required": []}
PARALELA = True
RISCO = "leitura"


def executar(args, ctx):
    from atenaspy.rotas import arquivos
    alvo = str(args.get("dir") or "")
    _acesso.exigir(alvo, ctx.get("projetos"))
    return arquivos.listar({"dir": [alvo]})
