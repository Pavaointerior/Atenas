"""Ferramenta editar: troca um trecho exato de um arquivo, sem reenviá-lo inteiro."""

from atenaspy.modulos.ferramentas import _acesso

NOME = "editar"
CATEGORIA = "Arquivos: escrita"
DESCRICAO = ("Troca um trecho exato de um arquivo de texto. `antigo` deve aparecer uma única vez "
             "(senão inclua mais contexto, ou use todas=true). `novo` vazio apaga o trecho.")
PARAMETROS = {"type": "object", "properties": {
    "caminho": {"type": "string"},
    "antigo": {"type": "string", "description": "trecho exato a trocar"},
    "novo": {"type": "string"},
    "todas": {"type": "boolean", "description": "trocar todas as ocorrências"}},
    "required": ["caminho", "antigo", "novo"]}
PARALELA = False
RISCO = "escrita"


def executar(args, ctx):
    from atenaspy.rotas import arquivos
    alvo = str(args.get("caminho") or "")
    _acesso.exigir(alvo, ctx.get("projetos"), escrita=True)
    antigo, novo = args.get("antigo"), args.get("novo")
    if not isinstance(antigo, str) or antigo == "":
        raise ValueError("campo 'antigo' obrigatorio: o trecho exato a trocar")
    if not isinstance(novo, str):
        raise ValueError("campo 'novo' obrigatorio (pode ser vazio para apagar o trecho)")
    texto = arquivos.ler({"caminho": [alvo]})["conteudo"]
    vezes = texto.count(antigo)
    if vezes == 0:
        raise ValueError("trecho nao encontrado: releia o arquivo e copie o trecho exato")
    if vezes > 1 and not args.get("todas"):
        raise ValueError("o trecho aparece %d vezes: inclua mais contexto ou use todas=true" % vezes)
    resultado = arquivos.gravar({}, {"caminho": alvo, "conteudo": texto.replace(antigo, novo)})
    resultado["trocas"] = vezes
    return resultado
