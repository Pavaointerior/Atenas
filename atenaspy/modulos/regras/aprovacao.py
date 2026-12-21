"""Regra Aprovação: o usuário aprova antes de certas ferramentas rodarem."""

TIPO = "aprovacao"
ROTULO = "Aprovação"
AJUDA = "Pausa o agente antes da ferramenta e espera o usuário aprovar ou recusar."
CAMPOS = [{"nome": "quando", "rotulo": "Pedir aprovação antes de", "tipo": "escolha",
           "opcoes": ["escrita", "acao", "tudo"],
           "rotulos": {"escrita": "gravar, editar e apagar",
                       "acao": "terminal e navegador",
                       "tudo": "qualquer ferramenta"}}]


def frase(params):
    return ("APROVAÇÃO: algumas ferramentas só rodam depois que o usuário aprova; "
            "se ele recusar, não insista: pare e pergunte o que fazer.")


def antes_chamada(params, estado, chamada):
    if params["quando"] == "tudo" or chamada["risco"] == params["quando"]:
        return {"aprovar": "O agente quer usar %s. Aprovar?" % chamada["nome"]}
    return None
