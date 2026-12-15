"""Prompt geral na tela: ler, gravar e restaurar `dados/prompts/*.md`.

O turno lê o arquivo a cada mensagem, então salvar aqui vale imediatamente —
sem rebuild e sem reiniciar o app.
"""

from atenaspy.nucleo import caminhos, prompts


def ler(consulta):
    """Os textos atuais e o padrão de cada um (para a tela e o restaurar)."""
    return {"prompts": [{"nome": nome,
                         "texto": prompts.texto(caminhos.dados(), nome),
                         "padrao": prompts.padrao(nome)}
                        for nome in prompts.NOMES]}


def salvar(consulta, corpo):
    nome = str(corpo.get("nome") or "").strip().lower()
    if corpo.get("restaurar"):
        padrao = prompts.padrao(nome)
        if not padrao:
            raise ValueError("prompt desconhecido: " + nome)
        prompts.gravar(caminhos.dados(), nome, padrao)
        return {"ok": True, "nome": nome, "texto": padrao, "restaurado": True}
    texto = prompts.gravar(caminhos.dados(), nome, corpo.get("texto"))
    return {"ok": True, "nome": nome, "texto": texto}
