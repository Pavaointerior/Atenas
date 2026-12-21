"""Ferramenta nav_print: navegador do agente."""

NOME = "nav_print"
CATEGORIA = "Navegador"
DESCRICAO = "Tira um screenshot da tela do navegador e o entrega ao modelo na chamada seguinte."
PARAMETROS = {
    "type": "object",
    "properties": {},
    "required": []
}
PARALELA = False
RISCO = "acao"


def executar(args, ctx):
    from atenaspy.nucleo import navegacao
    return navegacao.captura()
