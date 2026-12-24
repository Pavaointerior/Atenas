"""Um arquivo por provedor. O resto do app só fala com este catálogo.

Molde de cada arquivo:
    NOME, ROTULO, HOSTS
    niveis(modelo) -> [nivel]        esforços aceitos ([] = só o padrão da API)
    aplicar(corpo, modelo, nivel)    escreve os campos do provedor no corpo
    preparar(mensagens, corpo)       histórico no formato que o provedor exige
    guardar(extras, bloco)           o que precisa voltar no passo seguinte
Nível vazio é o padrão da API: nada é enviado.
"""

from urllib.parse import urlparse

from atenaspy.provedores import (deepseek, generico, google, openrouter,
                                 tokenharbor, tokenrouter)

MODULOS = {m.NOME: m for m in (google, deepseek, openrouter, tokenrouter,
                               tokenharbor, generico)}
FORMATOS = ("auto",) + tuple(MODULOS)


def detectar(url):
    """Nome do formato pelo endereço; desconhecido é o genérico."""
    host = (urlparse(str(url or "")).hostname or "").lower()
    for modulo in MODULOS.values():
        if any(trecho in host for trecho in modulo.HOSTS):
            return modulo.NOME
    return generico.NOME


def de(provedor):
    """Módulo que atende o cartão: o escolhido nele ou o do endereço."""
    formato = provedor.get("formato") or "auto"
    if formato not in MODULOS:
        formato = detectar(provedor.get("url"))
    return MODULOS[formato]
