"""Tipos de regra do Atenas: um arquivo por tipo.

Molde: TIPO, ROTULO, AJUDA, CAMPOS, frase(params) -> str ("" = nada entra no prompt).

Ganchos opcionais. O laço só os chama; nunca conhece a regra pelo nome:
    rodada(params, estado)
        antes de cada passo; estado = {"rodada", "chamadas", "segundos", "tokens"}.
        Devolve None ou {"ferramentas": False, "aviso": texto}.
    antes_chamada(params, estado, chamada)
        antes de cada ferramenta; chamada = {"nome", "argumentos", "risco"};
        estado["historico"] = [(nome, argumentos, risco)].
        Devolve None, {"bloquear": texto} ou {"aprovar": texto}.
    resultado(params, texto) -> texto
        depois de cada ferramenta (só resultado de texto, nunca imagem).
    pensamento(params) -> {"ligado": bool, "esforco": "baixo" | None}
        intenção sobre o raciocínio; o provedor traduz para o formato dele.
    paralelo(params) -> bool
        liga a execução conjunta das ferramentas seguras.
    limite(params) -> int
        tamanho máximo de resultado; o laço o informa às ferramentas que paginam.

    avisos(regras) -> [texto]
        avisos de combinação arriscada, vistos na tela de cadastro (não bloqueiam).

Atributo opcional: TETO = True marca a regra como teto do turno (passos, chamadas, tempo, tokens).

Arquivos que começam com _ são auxiliares: o catálogo os ignora.
"""
