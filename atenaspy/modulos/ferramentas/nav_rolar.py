"""Ferramenta nav_rolar: navegador do agente."""

NOME = "nav_rolar"
CATEGORIA = "Navegador"
DESCRICAO = "Rola a página do navegador e devolve a nova tela."
PARAMETROS = {
    "type": "object",
    "properties": {
        "direcao": {
            "type": "string",
            "enum": [
                "baixo",
                "cima",
                "topo",
                "fim"
            ]
        }
    },
    "required": []
}
PARALELA = False
RISCO = "acao"


def executar(args, ctx):
    from atenaspy.nucleo import navegacao
    return navegacao.rolar(str(args.get("direcao") or "baixo"))
