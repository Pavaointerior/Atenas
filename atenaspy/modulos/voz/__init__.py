"""Voz do Atenas: um arquivo por tipo de provedor de voz (speech to speech).

Molde (o catálogo lê estes campos e não conhece nenhum provedor pelo nome):
    NOME       identificador do tipo (aparece no cartão do provedor)
    ROTULO     nome que a tela mostra
    ENDERECO   endereço do socket (wss://...)
    MODELOS    lista de modelos aceitos
    AUTENTICACAO  como a chave vai na ligação ("chave" ou "token")
    VOZES      vozes prontas que a tela oferece (lista de nomes)
    ENTRADA    formato do áudio que vai ("pcm16k_mono")
    SAIDA      formato do áudio que volta ("pcm24k_mono")
    abrir(modelo, voz, instrucoes, chave) -> dict  a mensagem de abertura da sessão
    evento(cru) -> dict  traduz um evento do provedor para o evento interno

Evento interno: {"tipo": "audio", "dados": bytes} | {"tipo": "fala", "texto": str}
                 {"tipo": "transcricao", "texto": str} | {"tipo": "fim"} |
                 {"tipo": "chamada", "nome", "argumentos", "id"} | {"tipo": "erro", "texto"}

Arquivos que começam com _ são auxiliares: o catálogo os ignora.
"""

import importlib
import pkgutil

CAMPOS = ("NOME", "ROTULO", "ENDERECO", "MODELOS", "AUTENTICACAO", "VOZES",
          "ENTRADA", "SAIDA", "abrir", "evento")


def tipos():
    """{NOME: módulo} de todos os tipos de voz da pasta."""
    itens = {}
    for info in pkgutil.iter_modules(__path__):
        if info.name.startswith("_"):
            continue
        modulo = importlib.import_module(__name__ + "." + info.name)
        faltam = [campo for campo in CAMPOS if not hasattr(modulo, campo)]
        if faltam:
            raise ValueError("modulo %s sem: %s" % (modulo.__name__, ", ".join(faltam)))
        if modulo.NOME in itens:
            raise ValueError("nome repetido: " + modulo.NOME)
        itens[modulo.NOME] = modulo
    return itens
