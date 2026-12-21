"""Ferramenta criar_pasta."""

from atenaspy.modulos.ferramentas import _acesso

NOME = "criar_pasta"
CATEGORIA = "Arquivos: escrita"
DESCRICAO = "Cria uma pasta (e as pastas pai que faltarem) no app."
PARAMETROS = {"type": "object", "properties": {"caminho": {"type": "string"}},
              "required": ["caminho"]}
PARALELA = False
RISCO = "escrita"


def executar(args, ctx):
    from atenaspy.rotas import arquivos
    alvo = str(args.get("caminho") or "")
    _acesso.exigir(alvo, ctx.get("projetos"), escrita=True)
    return arquivos.criar_pasta({}, {"caminho": alvo})
