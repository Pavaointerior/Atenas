"""Configuração do modo voz (falar e ouvir): um cartão só.

`dados/voz.json` guarda tipo, modelo, voz e idioma. A chave fica em
`dados/segredos.json` na chave "voz", o mesmo arquivo dos provedores de texto.
A lista de tipos e de vozes vem dos módulos em `atenaspy/modulos/voz/`: a tela
desenha o que existe agora, nada é copiado para dados.
"""

import json
import os

from atenaspy.modulos import voz as modulos_voz

CHAVE_SEGREDO = "voz"
CFG_PADRAO = {"tipo": "", "modelo": "", "voz": "", "idioma": "", "jeito": ""}


def _mascarar(chave):
    from atenaspy.nucleo import config

    return config.mascarar(chave)


def _ler_json(caminho, padrao):
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        return dados if isinstance(dados, dict) else dict(padrao)
    except (OSError, ValueError):
        return dict(padrao)


def _gravar_json(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    temporario = caminho + ".tmp"
    descritor = os.open(temporario, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descritor, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=2)
        arquivo.write("\n")
    os.replace(temporario, caminho)


def _caminho(pasta_dados):
    return os.path.join(pasta_dados, "voz.json")


def _segredos(pasta_dados):
    return _ler_json(os.path.join(pasta_dados, "segredos.json"), {})


def chave(pasta_dados):
    return str(_segredos(pasta_dados).get(CHAVE_SEGREDO) or "")


def _completar(dados, tipos):
    saida = dict(CFG_PADRAO)
    saida.update({k: v for k, v in dados.items() if k in CFG_PADRAO})
    if saida["tipo"] not in tipos:
        saida["tipo"] = next(iter(tipos), "")
    modulo = tipos.get(saida["tipo"])
    if modulo is not None:
        if saida["modelo"] not in modulo.MODELOS:
            saida["modelo"] = modulo.MODELOS[0] if modulo.MODELOS else ""
        if saida["voz"] not in modulo.VOZES:
            saida["voz"] = modulo.VOZES[0] if modulo.VOZES else ""
        if not saida["idioma"]:
            saida["idioma"] = getattr(modulo, "IDIOMA", "")
    return saida


def ler(pasta_dados):
    tipos = modulos_voz.tipos()
    dados = _completar(_ler_json(_caminho(pasta_dados), CFG_PADRAO), tipos)
    dados["tem_chave"] = bool(chave(pasta_dados))
    dados["chave"] = _mascarar(chave(pasta_dados))
    return dados


def catalogo():
    """Tipos de voz que a tela oferece, com o que cada um aceita."""
    saida = []
    for nome, modulo in sorted(modulos_voz.tipos().items()):
        saida.append({"nome": nome, "rotulo": modulo.ROTULO,
                      "modelos": list(modulo.MODELOS), "vozes": list(modulo.VOZES),
                      "idioma": getattr(modulo, "IDIOMA", ""),
                      "entrada": modulo.ENTRADA, "saida": modulo.SAIDA})
    return saida


def publico(pasta_dados):
    from atenaspy.nucleo import voz_chaves

    return {"voz": {**ler(pasta_dados), "chaves": voz_chaves.publico(pasta_dados)},
            "tipos": catalogo()}


def salvar(pasta_dados, corpo):
    """Valida e grava. A chave vazia não apaga a guardada."""
    tipos = modulos_voz.tipos()
    tipo = str(corpo.get("tipo") or "").strip()
    if tipo not in tipos:
        raise ValueError("tipo de voz desconhecido: " + (tipo or "(vazio)"))
    modulo = tipos[tipo]
    modelo = str(corpo.get("modelo") or "").strip()
    if not modulo.MODELOS:
        raise ValueError("este tipo nao oferece modelo")
    if modelo not in modulo.MODELOS:
        raise ValueError("modelo nao aceito por %s: %s" % (modulo.ROTULO, modelo or "(vazio)"))
    vozes = list(modulo.VOZES)
    voz_escolhida = str(corpo.get("voz") or "").strip()
    if vozes and voz_escolhida not in vozes:
        raise ValueError("voz nao existe em %s: %s" % (modulo.ROTULO, voz_escolhida or "(vazia)"))
    idioma = str(corpo.get("idioma") or getattr(modulo, "IDIOMA", "")).strip()
    dados = {"tipo": tipo, "modelo": modelo, "voz": voz_escolhida,
             "idioma": idioma, "jeito": str(corpo.get("jeito") or "").strip()[:300]}
    _gravar_json(_caminho(pasta_dados), dados)
    nova = str(corpo.get("chave") or "").strip()
    if nova:
        from atenaspy.nucleo import voz_chaves

        voz_chaves.guardar(pasta_dados, nova)
    return publico(pasta_dados)
