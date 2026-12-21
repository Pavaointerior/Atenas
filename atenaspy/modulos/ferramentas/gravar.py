"""Ferramenta gravar: cria ou sobrescreve um arquivo de texto do app."""

from atenaspy.modulos.ferramentas import _acesso

NOME = "gravar"
CATEGORIA = "Arquivos: escrita"
DESCRICAO = "Grava (cria ou sobrescreve) um arquivo de texto do app."
PARAMETROS = {"type": "object", "properties": {
    "caminho": {"type": "string"}, "conteudo": {"type": "string"}},
    "required": ["caminho", "conteudo"]}
PARALELA = False
RISCO = "escrita"


def executar(args, ctx):
    from atenaspy.rotas import arquivos
    alvo = str(args.get("caminho") or "")
    _acesso.exigir(alvo, ctx.get("projetos"), escrita=True)
    return arquivos.gravar({}, {"caminho": alvo, "conteudo": args.get("conteudo")})
