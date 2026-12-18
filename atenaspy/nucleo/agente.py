"""Agente do Atenas: conversa com as ferramentas reais do app.

O modo do agente decide o que ele pode fazer (igual ao UruChat):
    minimo → só conversa
    medio  → listar e ler
    total  → listar, ler, gravar e executar
Se houver projetos vinculados, as ferramentas de arquivo só enxergam
`workspace/<projeto>/...`.
"""

import json
import time

from atenaspy import ferramentas
from atenaspy.nucleo import agentes, anexos_agente, config, prompts, regras, sessoes, stream

LIMITE_RESULTADO = 8000
RODADAS = 8
MAX_CHAMADAS = 40
# Campos que o provedor aceita numa mensagem. O arquivo da sessão guarda mais
# que isso (o raciocínio do turno): esse extra não pode ir para a API.
CAMPOS_DA_API = ("role", "content", "tool_calls", "tool_call_id", "name")


def _para_api(mensagens):
    """Cópia das mensagens só com o que a API conhece (tira `raciocinio`)."""
    saida = []
    for mensagem in mensagens:
        item = {chave: valor for chave, valor in mensagem.items() if chave in CAMPOS_DA_API}
        anexos_agente.acrescentar_historico(item, mensagem.get("anexos"))
        saida.append(item)
    return saida

# O texto do prompt geral (sistema + economia) mora em `dados/prompts/*.md`,
# semeado de `atenaspy/prompts_padrao.py` e lido a cada turno por
# `atenaspy.nucleo.prompts`: editar na interface vale sem rebuild.

FERRAMENTAS = [
    {"type": "function", "function": {
        "name": "listar",
        "description": "Lista arquivos e pastas de um diretório do app.",
        "parameters": {"type": "object", "properties": {
            "dir": {"type": "string", "description": "pasta relativa à raiz; vazio = raiz"}},
            "required": []}}},
    {"type": "function", "function": {
        "name": "ler",
        "description": "Lê um arquivo de texto do app. Arquivo grande vem em partes: "
                       "se o resultado trouxer `proximo`, chame de novo com "
                       "inicio=<proximo> para continuar.",
        "parameters": {"type": "object", "properties": {
            "caminho": {"type": "string"},
            "inicio": {"type": "integer",
                       "description": "posição (em caracteres) onde começar; padrão 0"}},
            "required": ["caminho"]}}},
    {"type": "function", "function": {
        "name": "ver_imagem",
        "description": "Abre uma imagem do app (jpg, png, webp, gif) e a entrega ao modelo na chamada seguinte.",
        "parameters": {"type": "object", "properties": {
            "caminho": {"type": "string"}}, "required": ["caminho"]}}},
    {"type": "function", "function": {
        "name": "gravar",
        "description": "Grava (cria ou sobrescreve) um arquivo de texto do app.",
        "parameters": {"type": "object", "properties": {
            "caminho": {"type": "string"}, "conteudo": {"type": "string"}},
            "required": ["caminho", "conteudo"]}}},
    {"type": "function", "function": {
        "name": "executar",
        "description": "Executa um comando shell no sandbox do app.",
        "parameters": {"type": "object", "properties": {
            "cmd": {"type": "string"}, "prazo": {"type": "integer"}},
            "required": ["cmd"]}}},
    {"type": "function", "function": {
        "name": "nav_abrir",
        "description": "Abre um site no navegador do app e devolve a página: texto e lista numerada do que dá para clicar.",
        "parameters": {"type": "object", "properties": {
            "url": {"type": "string", "description": "ex.: youtube.com ou https://exemplo.com"}},
            "required": ["url"]}}},
    {"type": "function", "function": {
        "name": "nav_ver",
        "description": "Mostra a página atual do navegador (texto e elementos numerados da tela). As outras nav_* já devolvem isso; use só para atualizar.",
        "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {
        "name": "nav_clicar",
        "description": "Clica no elemento de número n da lista mais recente do navegador.",
        "parameters": {"type": "object", "properties": {
            "n": {"type": "integer"}}, "required": ["n"]}}},
    {"type": "function", "function": {
        "name": "nav_digitar",
        "description": "Escreve texto no campo n (ou escolhe a opção de uma lista). enviar=true aperta Enter depois (pesquisar, enviar).",
        "parameters": {"type": "object", "properties": {
            "n": {"type": "integer"}, "texto": {"type": "string"},
            "enviar": {"type": "boolean"}}, "required": ["n", "texto"]}}},
    {"type": "function", "function": {
        "name": "nav_rolar",
        "description": "Rola a página do navegador e devolve a nova tela.",
        "parameters": {"type": "object", "properties": {
            "direcao": {"type": "string", "enum": ["baixo", "cima", "topo", "fim"]}},
            "required": []}}},
    {"type": "function", "function": {
        "name": "nav_voltar",
        "description": "Volta uma página no navegador.",
        "parameters": {"type": "object", "properties": {}, "required": []}}},
    {"type": "function", "function": {
        "name": "nav_print",
        "description": "Tira um screenshot da tela do navegador e o entrega ao modelo na chamada seguinte.",
        "parameters": {"type": "object", "properties": {}, "required": []}}},
]


def _dentro_de_projetos(caminho, projetos):
    if not projetos or "raiz" in projetos:
        return True
    texto = str(caminho or "").strip().lstrip("/")
    return any(texto == "workspace/" + p or texto.startswith("workspace/" + p + "/")
               for p in projetos)


def _navegar(nome, dados):
    """Ferramentas do navegador do agente (atenaspy/nucleo/navegacao.py)."""
    if nome == "nav_abrir":
        return ferramentas.nav_abrir(str(dados.get("url") or ""))
    if nome == "nav_ver":
        return ferramentas.nav_ver()
    if nome == "nav_clicar":
        return ferramentas.nav_clicar(dados.get("n"))
    if nome == "nav_digitar":
        return ferramentas.nav_digitar(
            dados.get("n"), str(dados.get("texto") or ""), bool(dados.get("enviar")))
    if nome == "nav_rolar":
        return ferramentas.nav_rolar(str(dados.get("direcao") or "baixo"))
    if nome == "nav_voltar":
        return ferramentas.nav_voltar()
    if nome == "nav_print":
        return ferramentas.nav_print()
    raise ValueError("ferramenta desconhecida: " + nome)


def executar_ferramenta(nome, argumentos, permitidas=(), projetos=(), so_anexos=False):
    """Executa uma ferramenta respeitando o modo e os projetos do agente."""
    if nome not in permitidas:
        raise ValueError("ferramenta nao permitida neste modo: " + str(nome))
    try:
        dados = json.loads(argumentos or "{}")
    except ValueError:
        raise ValueError("argumentos nao sao JSON valido")
    if not isinstance(dados, dict):
        raise TypeError("argumentos devem ser um objeto")

    if nome == "listar":
        alvo = str(dados.get("dir") or "")
        if not anexos_agente.liberado(alvo, so_anexos, _dentro_de_projetos(alvo, projetos)):
            raise ValueError("fora dos projetos do agente: " + alvo)
        resultado = ferramentas.listar({"dir": [alvo]})
    elif nome == "ler":
        alvo = str(dados.get("caminho") or "")
        if not anexos_agente.liberado(alvo, so_anexos, _dentro_de_projetos(alvo, projetos)):
            raise ValueError("fora dos projetos do agente: " + alvo)
        resultado = anexos_agente.trecho(ferramentas.ler({"caminho": [alvo]}),
                                         dados.get("inicio"), LIMITE_RESULTADO)
    elif nome == "ver_imagem":
        alvo = str(dados.get("caminho") or "")
        if not anexos_agente.liberado(alvo, so_anexos, _dentro_de_projetos(alvo, projetos)):
            raise ValueError("fora dos projetos do agente: " + alvo)
        resultado = _ver_imagem(alvo)
    elif nome == "gravar":
        alvo = str(dados.get("caminho") or "")
        if not _dentro_de_projetos(alvo, projetos):
            raise ValueError("fora dos projetos do agente: " + alvo)
        resultado = ferramentas.gravar({}, {
            "caminho": alvo, "conteudo": dados.get("conteudo")})
    elif nome == "executar":
        resultado = ferramentas.executar_shell(dados.get("cmd"),
                                              prazo=dados.get("prazo") or 20)
    elif nome.startswith("nav_"):
        resultado = _navegar(nome, dados)
    else:
        raise ValueError("ferramenta desconhecida: " + str(nome))

    texto = json.dumps(resultado, ensure_ascii=False)
    # Imagem (ver_imagem, nav_print) viaja no campo `_dataUrl`, que o laço tira
    # do texto: cortar aqui quebraria o JSON e a imagem se perderia.
    leva_imagem = isinstance(resultado, dict) and "_dataUrl" in resultado
    if len(texto) > LIMITE_RESULTADO and not leva_imagem:
        texto = texto[:LIMITE_RESULTADO] + "...(truncado)"
    return texto


def permitidas_do_agente(registro_agente, efeito=None):
    """Ferramentas do modo, estreitadas pelas regras do agente.

    O modo dá o conjunto; a regra só estreita: `bloquear` tira, `permitir`
    deixa apenas o que foi listado. Regra nunca amplia o que o modo negou.
    """
    modo = registro_agente["modo"] if registro_agente else "total"
    nomes = list(agentes.ferramentas_do_modo(modo))
    efeito = efeito or {}
    if efeito.get("bloquear"):
        nomes = [nome for nome in nomes if nome not in efeito["bloquear"]]
    if efeito.get("permitir"):
        nomes = [nome for nome in nomes if nome in efeito["permitir"]]
    return nomes


def _sistema(pasta_dados, agente, passos=None, chamadas=None, trechos=()):
    """Prompt do turno: texto editável de `dados/prompts` + o que vem do agente.

    Ordem fixa: sistema -> economia -> regras -> identidade ->
    modo/ferramentas -> projetos. O comum fica na frente (ajuda o cache do
    provedor) e o que é do agente fica no fim.
    """
    valores = {"passos": (RODADAS - 1) if passos is None else passos,
               "chamadas": MAX_CHAMADAS if chamadas is None else chamadas}
    partes = [
        prompts.texto(pasta_dados, "sistema"),
        prompts.substituir(prompts.texto(pasta_dados, "economia"), valores),
    ]
    # Texto das regras do agente: escrito pelo código a partir dos parâmetros.
    partes += [texto for texto in (trechos or ()) if texto]
    if agente:
        if agente["identidade"].strip():
            partes.append("Sua identidade:\n" + agente["identidade"].strip())
        partes.append("Modo: {}. Ferramentas: {}.".format(
            agente["modo"],
            ", ".join(agentes.ferramentas_do_modo(agente["modo"])) or "nenhuma"))
        if agente["projetos"]:
            partes.append("Você só enxerga estes projetos do Workspace: "
                          + ", ".join(agente["projetos"]) + ".")
    return "\n\n".join(partes)


def _imagem(anexo):
    """Anexo que a API recebe como imagem (data URL de imagem)."""
    return (str(anexo.get("tipo") or "").startswith("image/")
            and str(anexo.get("dataUrl") or "").startswith("data:"))


LIMITE_IMAGEM = 12 * 1024 * 1024
TIPOS_IMAGEM = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
                ".webp": "image/webp", ".gif": "image/gif"}


def _ver_imagem(pedido):
    """Le a imagem e devolve o resultado da ferramenta com a data URL.

    O content de uma mensagem "tool" so aceita texto, entao a imagem viaja
    num campo interno que o laco retira do texto e anexa na chamada seguinte.
    """
    import base64
    import os

    from atenaspy.nucleo import caminhos
    alvo = caminhos.resolver(pedido)
    if not os.path.isfile(alvo):
        raise ValueError("imagem inexistente: " + pedido)
    ext = os.path.splitext(alvo)[1].lower()
    if ext not in TIPOS_IMAGEM:
        raise ValueError("formato nao suportado para visao: " + (ext or "sem extensao"))
    tamanho = os.path.getsize(alvo)
    if tamanho > LIMITE_IMAGEM:
        raise ValueError(f"imagem grande demais ({tamanho // 1024} KB); limite {LIMITE_IMAGEM // 1024} KB")
    with open(alvo, "rb") as arquivo:
        bruto = arquivo.read()
    return {"ok": True, "imagem": True, "tipo": TIPOS_IMAGEM[ext],
            "tamanho": tamanho, "caminho": caminhos.relativo(alvo),
            "_dataUrl": "data:{};base64,{}".format(TIPOS_IMAGEM[ext],
                                               base64.b64encode(bruto).decode("ascii"))}


def _corpo_usuario(texto, anexos):
    """Mensagem do usuário no formato da API.

    O nome de um anexo que não é imagem entra no próprio texto: o modelo
    precisa saber que recebeu o arquivo, e o registro da sessão continua
    legível (só texto, nome e tipo).
    """
    limpo = str(texto or "").strip()
    linhas = anexos_agente.linhas_do_turno(anexos, _imagem)
    if linhas:
        limpo = (limpo + "\n" if limpo else "") + "\n".join(linhas)
    imagens = [a for a in anexos if _imagem(a)]
    if not imagens:
        return {"role": "user", "content": limpo}
    partes = [{"type": "text", "text": limpo}]
    for anexo in imagens:
        partes.append({"type": "image_url",
                       "image_url": {"url": anexo.get("dataUrl") or ""}})
    return {"role": "user", "content": partes}


def responder(pasta_dados, ident_sessao, texto, ao_evento, agente_id="",
              modelo="", anexos=(), parar=None, fila=None, ao_evento_rede=None):
    """Roda um turno completo e devolve o texto final.

    ao_evento recebe os eventos da conversa (raciocinio, delta, chamada,
    resultado, usuario, fim). `parar()` devolve True quando o turno deve parar
    no próximo ponto seguro; `fila()` devolve a mensagem digitada enquanto o
    agente respondia (ou None).
    """
    anexos = [a for a in (anexos or ()) if isinstance(a, dict)]
    if not str(texto or "").strip() and not anexos:
        raise ValueError("mensagem vazia")

    registro_agente = (agentes.obter(pasta_dados, agente_id)
                       if str(agente_id or "").strip() else None)
    escolhido = (str(modelo or "").strip()
                 or (registro_agente["modelo"] if registro_agente else ""))
    alvo = config.resolver_modelo(pasta_dados, escolhido or None)
    efeito = regras.efetivo(pasta_dados, (registro_agente or {}).get("regras") or [])
    permitidas = permitidas_do_agente(registro_agente, efeito)
    projetos_agente = registro_agente["projetos"] if registro_agente else []
    so_anexos = bool(registro_agente) and registro_agente["modo"] == "minimo"
    esquemas = [f for f in FERRAMENTAS if f["function"]["name"] in permitidas] or None
    janela = int(alvo["provedor"].get("contexto") or 0)

    anterior = sessoes.ler(pasta_dados, ident_sessao)
    # Precedência: regra do agente > campo do agente > padrão do app.
    passos_agente = efeito["passos"] or ((registro_agente or {}).get("passos") or RODADAS)
    chamadas_agente = (efeito["chamadas"]
                       or ((registro_agente or {}).get("chamadas") or MAX_CHAMADAS))
    mensagens = [{"role": "system", "content": _sistema(
        pasta_dados, registro_agente, passos=max(1, passos_agente - 1),
        chamadas=chamadas_agente, trechos=efeito["textos"])}]
    mensagens += _para_api(anterior["mensagens"])

    nova = {"role": "user", "content": str(texto or "").strip()}
    if anexos:
        nova["anexos"] = [anexos_agente.registro(a) for a in anexos]
    sessoes.anexar(pasta_dados, ident_sessao, nova)
    mensagens.append(_corpo_usuario(nova["content"], anexos))
    if registro_agente:
        sessoes.atualizar_meta(pasta_dados, ident_sessao, agente=registro_agente["id"])

    n_chamadas = 0
    limite_rodadas = max(2, passos_agente)
    for rodada in range(1, limite_rodadas + 1):
        if parar and parar():
            return ""
        sem_ferramentas = rodada >= limite_rodadas or n_chamadas >= chamadas_agente
        lembrete = ""
        if sem_ferramentas:
            lembrete = (f"[sistema] Limite deste turno atingido ({rodada} passos, {n_chamadas} chamadas de ferramenta). As ferramentas foram desligadas. Responda agora, em português, com o que já foi feito e diga com clareza o que ficou faltando, para o usuário decidir se continua.")
        elif rodada >= limite_rodadas - 2 or n_chamadas >= chamadas_agente - 10:
            lembrete = (f"[sistema] Você está perto do limite deste turno (passo {rodada} de {limite_rodadas}, {n_chamadas} de {chamadas_agente} chamadas de ferramenta). No último passo as ferramentas serão desligadas. Termine o essencial e prepare a resposta final.")
        para_chamar = (mensagens + [{"role": "user", "content": lembrete}]) if lembrete else mensagens
        final = None
        raciocinio = ""
        inicio = time.time()
        # Fronteira de rodada: a tela fecha o grupo de execuções anterior para
        # que cada chamada ao modelo tenha o seu.
        ao_evento({"tipo": "rodada"})
        for evento in stream.conversar(alvo, para_chamar, esquemas,
                                       escolha="none" if sem_ferramentas else "auto",
                                       ao_evento=ao_evento_rede, cancelado=parar):
            if parar and parar():
                return ""
            if evento["tipo"] in ("delta", "raciocinio"):
                ao_evento({"tipo": evento["tipo"], "texto": evento["texto"]})
                if evento["tipo"] == "raciocinio":
                    raciocinio += evento["texto"]
                continue
            final = evento
        if final is None:
            raise ValueError("o provedor nao respondeu")

        mensagem = final["mensagem"]
        if sem_ferramentas:
            mensagem.pop("tool_calls", None)
        mensagens.append(mensagem)
        # O que fica salvo leva o raciocínio do turno; o que vai para a API,
        # na rodada seguinte, continua sendo só a mensagem pura.
        salvo = dict(mensagem)
        if raciocinio:
            salvo["raciocinio"] = raciocinio
        # A duração do trecho fica no registro: ao reabrir a conversa o selo
        # volta ao lado do texto. A API não recebe este campo (_para_api).
        salvo["duracao"] = round(max(0.0, time.time() - inicio), 1)
        sessoes.anexar(pasta_dados, ident_sessao, salvo)

        chamadas = mensagem.get("tool_calls") or []
        if not chamadas:
            ao_evento({"tipo": "fim", "uso": final.get("uso") or {}, "janela": janela})
            # Mensagem digitada durante a resposta: o turno continua com ela.
            extra = fila() if fila else None
            if extra:
                ao_evento({"tipo": "usuario", "texto": extra})
                item = {"role": "user", "content": extra}
                mensagens.append(item)
                sessoes.anexar(pasta_dados, ident_sessao, item)
                continue
            return mensagem.get("content") or ""

        recado = None
        for chamada in chamadas:
            if parar and parar():
                return ""
            if recado is None and fila:
                recado = fila()
            if recado is not None:
                # Mensagem nova do usuario: esta chamada nao roda. A API exige
                # uma resposta para cada tool_call, entao ela recebe um aviso.
                item = {"role": "tool", "tool_call_id": chamada.get("id") or "",
                        "content": json.dumps(
                            {"erro": "pulada: o usuario enviou uma mensagem"},
                            ensure_ascii=False)}
                mensagens.append(item)
                sessoes.anexar(pasta_dados, ident_sessao, item)
                continue
            n_chamadas += 1
            funcao = chamada.get("function") or {}
            nome = funcao.get("name") or ""
            argumentos = funcao.get("arguments") or ""
            ao_evento({"tipo": "chamada", "nome": nome, "argumentos": argumentos,
                       "id": chamada.get("id") or ""})
            try:
                resultado = executar_ferramenta(nome, argumentos, permitidas,
                                                projetos_agente, so_anexos)
            except Exception as erro:  # noqa: BLE001 - borda do sistema: falha isolada nao deve derrubar o processo
                resultado = json.dumps({"erro": str(erro)}, ensure_ascii=False)
            pendente = ""
            try:
                bruto = json.loads(resultado)
            except ValueError:
                bruto = None
            if isinstance(bruto, dict) and bruto.get("_dataUrl"):
                pendente = bruto.pop("_dataUrl")
                resultado = json.dumps(bruto, ensure_ascii=False)
            ao_evento({"tipo": "resultado", "nome": nome, "id": chamada.get("id") or "",
                       "resultado": resultado[:400]})
            item = {"role": "tool", "tool_call_id": chamada.get("id") or "",
                    "content": resultado}
            mensagens.append(item)
            sessoes.anexar(pasta_dados, ident_sessao, item)
            if pendente:
                # A imagem nao cabe no resultado da ferramenta: vai como
                # mensagem de usuario com bloco image_url na chamada seguinte.
                aviso = {"role": "user", "content": [
                    {"type": "text", "text": "[imagem aberta: {}]".format(bruto.get("caminho", ""))},
                    {"type": "image_url", "image_url": {"url": pendente}}]}
                mensagens.append(aviso)
        if recado is None and fila:
            recado = fila()
        if recado is not None:
            # Mensagem digitada durante o passo: entra agora, antes da
            # proxima chamada ao modelo, e nao so no fim do turno.
            ao_evento({"tipo": "usuario", "texto": recado})
            item = {"role": "user", "content": recado}
            mensagens.append(item)
            sessoes.anexar(pasta_dados, ident_sessao, item)

    ao_evento({"tipo": "fim", "uso": {}, "janela": janela})
    return ""
