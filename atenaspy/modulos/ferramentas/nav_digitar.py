"""Ferramenta nav_digitar: navegador do agente."""

NOME = "nav_digitar"
CATEGORIA = "Navegador"
DESCRICAO = "Escreve texto no campo n (ou escolhe a opção de uma lista). enviar=true aperta Enter depois (pesquisar, enviar)."
PARAMETROS = {
    "type": "object",
    "properties": {
        "n": {
            "type": "integer"
        },
        "texto": {
            "type": "string"
        },
        "enviar": {
            "type": "boolean"
        }
    },
    "required": [
        "n",
        "texto"
    ]
}
PARALELA = False
RISCO = "acao"


def executar(args, ctx):
    from atenaspy.nucleo import navegacao
    return navegacao.digitar(args.get("n"), str(args.get("texto") or ""), bool(args.get("enviar")))
