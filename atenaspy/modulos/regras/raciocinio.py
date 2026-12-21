"""Regra Raciocínio: liga, desliga ou encurta o raciocínio do modelo."""

TIPO = "raciocinio"
ROTULO = "Raciocínio"
AJUDA = "Desligado, curto ou livre. Cada provedor traduz isso para o formato dele."
CAMPOS = [{"nome": "nivel", "rotulo": "Nível", "tipo": "escolha",
           "opcoes": ["desligado", "curto", "livre"],
           "rotulos": {"desligado": "Desligado", "curto": "Curto", "livre": "Livre"}}]

_NIVEIS = {"desligado": {"ligado": False},
           "curto": {"ligado": True, "esforco": "baixo"},
           "livre": {"ligado": True, "esforco": None}}


def frase(params):
    if params["nivel"] == "curto":
        return "RACIOCÍNIO CURTO: raciocine de forma breve, só o necessário."
    return ""


def pensamento(params):
    return dict(_NIVEIS[params["nivel"]])
