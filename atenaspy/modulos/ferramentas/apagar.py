"""Ferramenta apagar: remove arquivo ou pasta."""

from atenaspy.modulos.ferramentas import _acesso

NOME = "apagar"
CATEGORIA = "Arquivos: escrita"
DESCRICAO = "Apaga um arquivo ou, com recursivo=true, uma pasta inteira do app. Não tem volta."
PARAMETROS = {"type": "object", "properties": {
    "caminho": {"type": "string"},
    "recursivo": {"type": "boolean", "description": "obrigatório para apagar pasta"}},
    "required": ["caminho"]}
PARALELA = False
RISCO = "escrita"


def executar(args, ctx):
    from atenaspy.rotas import arquivos
    alvo = str(args.get("caminho") or "")
    _acesso.exigir(alvo, ctx.get("projetos"), escrita=True)
    return arquivos.apagar({}, {"caminho": alvo, "recursivo": bool(args.get("recursivo"))})
