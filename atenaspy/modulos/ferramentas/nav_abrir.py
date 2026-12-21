"""Ferramenta nav_abrir: navegador do agente."""

NOME = "nav_abrir"
CATEGORIA = "Navegador"
DESCRICAO = "Abre um site no navegador do app e devolve a página: texto e lista numerada do que dá para clicar."
PARAMETROS = {
    "type": "object",
    "properties": {
        "url": {
            "type": "string",
            "description": "ex.: youtube.com ou https://exemplo.com"
        }
    },
    "required": [
        "url"
    ]
}
PARALELA = False
RISCO = "acao"


def executar(args, ctx):
    from atenaspy.nucleo import navegacao
    return navegacao.abrir(str(args.get("url") or ""))
