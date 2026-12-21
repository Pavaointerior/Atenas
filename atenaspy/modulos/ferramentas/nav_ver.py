"""Ferramenta nav_ver: navegador do agente."""

NOME = "nav_ver"
CATEGORIA = "Navegador"
DESCRICAO = "Mostra a página atual do navegador (texto e elementos numerados da tela). As outras nav_* já devolvem isso; use só para atualizar."
PARAMETROS = {
    "type": "object",
    "properties": {},
    "required": []
}
PARALELA = False
RISCO = "acao"


def executar(args, ctx):
    from atenaspy.nucleo import navegacao
    return navegacao.ver()
