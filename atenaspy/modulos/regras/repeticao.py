"""Regra Repetição: barra a mesma consulta repetida sem nada ter mudado."""

TIPO = "repeticao"
ROTULO = "Não repetir chamada igual"
AJUDA = "Barra uma ferramenta de leitura repetida igual, enquanto nada foi gravado ou executado entre as duas."
CAMPOS = []


def frase(params):
    return ("SEM REPETIÇÃO: não repita uma consulta igual; o resultado anterior "
            "continua valendo enquanto nada mudar.")


def antes_chamada(params, estado, chamada):
    if chamada["risco"] != "leitura":
        return None
    for nome, argumentos, risco in reversed(estado["historico"]):
        if risco != "leitura":
            return None  # algo foi alterado desde então: reler é legítimo
        if (nome, argumentos) == (chamada["nome"], chamada["argumentos"]):
            return {"bloquear": "Você já fez exatamente esta chamada neste turno e nada "
                                "mudou desde então; use o resultado anterior."}
    return None
