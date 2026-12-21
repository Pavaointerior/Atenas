"""Ferramenta ler_linhas: um intervalo de linhas de um arquivo, numeradas."""

from atenaspy.modulos.ferramentas import _acesso

NOME = "ler_linhas"
CATEGORIA = "Arquivos: leitura"
DESCRICAO = ("Lê um intervalo de linhas de um arquivo de texto, já numeradas (até 400 por "
             "chamada). Se o resultado trouxer `proxima`, continue a partir dela.")
PARAMETROS = {"type": "object", "properties": {
    "caminho": {"type": "string"},
    "de": {"type": "integer", "description": "primeira linha; padrão 1"},
    "ate": {"type": "integer", "description": "última linha; padrão 200 linhas depois de `de`"}},
    "required": ["caminho"]}
PARALELA = True
RISCO = "leitura"
MAXIMO = 400


def executar(args, ctx):
    from atenaspy.rotas import arquivos
    alvo = str(args.get("caminho") or "")
    _acesso.exigir(alvo, ctx.get("projetos"))
    lido = arquivos.ler({"caminho": [alvo]})
    linhas = lido["conteudo"].split("\n")
    total = len(linhas)
    de = max(1, int(args.get("de") or 1))
    if de > total:
        raise ValueError("o arquivo tem %d linhas" % total)
    ate = min(int(args.get("ate") or de + 199), total, de + MAXIMO - 1)
    corpo = "\n".join("%d: %s" % (i, linhas[i - 1]) for i in range(de, ate + 1))
    dados = {"caminho": lido["caminho"], "de": de, "ate": ate,
             "total_linhas": total, "conteudo": corpo}
    if ate < total:
        dados["proxima"] = ate + 1
    return dados
