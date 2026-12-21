"""Ferramenta nav_voltar: navegador do agente."""

NOME = "nav_voltar"
CATEGORIA = "Navegador"
DESCRICAO = "Volta uma página no navegador."
PARAMETROS = {
    "type": "object",
    "properties": {},
    "required": []
}
PARALELA = False
RISCO = "acao"


def executar(args, ctx):
    from atenaspy.nucleo import navegacao
    return navegacao.voltar()
