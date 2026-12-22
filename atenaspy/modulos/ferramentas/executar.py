"""Ferramenta executar: comando shell no sandbox do app."""

NOME = "executar"
CATEGORIA = "Terminal"
DESCRICAO = "Executa um comando shell no sandbox do app."
PARAMETROS = {"type": "object", "properties": {
    "cmd": {"type": "string"}, "prazo": {"type": "integer"}},
    "required": ["cmd"]}
PARALELA = False
RISCO = "acao"


def executar(args, ctx):
    from atenaspy.nucleo import caminhos, runtime
    return runtime.executar_shell(args.get("cmd"), prazo=args.get("prazo") or 20,
                                  cwd=caminhos.raiz())


def contexto(ctx):
    """No shell não há tradução de caminho: diz onde o workspace está de verdade."""
    from atenaspy.nucleo import caminhos

    return "No terminal, a pasta workspace/ fica em " + caminhos.workspace()
