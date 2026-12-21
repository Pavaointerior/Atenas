"""Ferramenta mover: move ou renomeia um arquivo ou pasta."""

from atenaspy.modulos.ferramentas import _acesso

NOME = "mover"
CATEGORIA = "Arquivos: escrita"
DESCRICAO = "Move ou renomeia um arquivo ou pasta do app. Recusa se o destino já existir."
PARAMETROS = {"type": "object", "properties": {
    "de": {"type": "string"}, "para": {"type": "string"}},
    "required": ["de", "para"]}
PARALELA = False
RISCO = "escrita"


def executar(args, ctx):
    from atenaspy.rotas import arquivos
    origem, destino = str(args.get("de") or ""), str(args.get("para") or "")
    _acesso.exigir(origem, ctx.get("projetos"), escrita=True)
    _acesso.exigir(destino, ctx.get("projetos"), escrita=True)
    return arquivos.renomear({}, {"de": origem, "para": destino})
