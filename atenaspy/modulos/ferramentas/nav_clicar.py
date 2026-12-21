"""Ferramenta nav_clicar: navegador do agente."""

NOME = "nav_clicar"
CATEGORIA = "Navegador"
DESCRICAO = "Clica no elemento de número n da lista mais recente do navegador."
PARAMETROS = {
    "type": "object",
    "properties": {
        "n": {
            "type": "integer"
        }
    },
    "required": [
        "n"
    ]
}
PARALELA = False
RISCO = "acao"


def executar(args, ctx):
    from atenaspy.nucleo import navegacao
    return navegacao.clicar(args.get("n"))
