"""Ferramenta memoria_gravar: o agente escreve na memória geral."""

NOME = "memoria_gravar"
CATEGORIA = "Memória"
DESCRICAO = ("Grava na memória sobre o usuário. Arquivos: perfil, preferencias, areas/nome "
             "(um por projeto ou assunto) e pessoas/nome. 'fato' acrescenta uma linha; "
             "'substitui' com um trecho da linha antiga a corrige; 'substitui' sem 'fato' "
             "apaga. Arquivo novo de areas ou pessoas exige 'descricao' de uma linha. "
             "'novo_termo' guarda uma expressão que o usuário usa ao dizer algo importante.")
PARAMETROS = {"type": "object", "properties": {
    "arquivo": {"type": "string"},
    "fato": {"type": "string"},
    "substitui": {"type": "string"},
    "descricao": {"type": "string"},
    "novo_termo": {"type": "string"}}}
PARALELA = False
RISCO = "escrita"


def executar(args, ctx):
    from atenaspy.nucleo import memoria

    resultado = {"ok": True}
    if args.get("novo_termo"):
        resultado = memoria.adicionar_termo(args["novo_termo"])
        if not args.get("arquivo"):
            return resultado
    return memoria.gravar(args.get("arquivo"), args.get("fato"), args.get("substitui"),
                          args.get("descricao"), ctx.get("agente") or "")


def contexto(ctx):
    return ("Grave na memória, antes de responder, quando o usuário decidir algo, corrigir "
            "você, disser o que gosta ou não gosta, contar um fato que ainda valerá no mês "
            "que vem ou pedir para lembrar. Grave só o que ele disse, nunca conclusões suas, "
            "e nunca senhas, chaves ou documentos. Corrija a linha antiga em vez de repetir. "
            "Não pergunte se pode gravar e não diga no texto que gravou.")


def lembrete(texto):
    from atenaspy.modulos import cutucao

    return cutucao.lembrete(texto)
