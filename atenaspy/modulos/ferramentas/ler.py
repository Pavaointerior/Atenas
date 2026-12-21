"""Ferramenta ler: arquivo de texto do app, em partes."""

from atenaspy.modulos.ferramentas import _acesso

NOME = "ler"
CATEGORIA = "Arquivos: leitura"
DESCRICAO = ("Lê um arquivo de texto do app. Arquivo grande vem em partes: se o "
             "resultado trouxer `proximo`, chame de novo com inicio=<proximo> para continuar.")
PARAMETROS = {"type": "object", "properties": {
    "caminho": {"type": "string"},
    "inicio": {"type": "integer",
               "description": "posição (em caracteres) onde começar; padrão 0"}},
    "required": ["caminho"]}
PARALELA = True
RISCO = "leitura"
LIMITE_PAGINA = 8000


def executar(args, ctx):
    from atenaspy.nucleo import anexos_agente
    from atenaspy.rotas import arquivos
    alvo = str(args.get("caminho") or "")
    _acesso.exigir(alvo, ctx.get("projetos"))
    limite = int(ctx.get("limite_resultado") or LIMITE_PAGINA)
    return anexos_agente.trecho(arquivos.ler({"caminho": [alvo]}), args.get("inicio"), limite)
