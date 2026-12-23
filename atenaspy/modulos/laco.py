"""Laço do agente: roda um turno lendo só o cadastro do agente.

O laço não conhece nenhuma ferramenta nem regra pelo nome: monta as ferramentas
pelo catálogo e chama os ganchos que cada regra declara (ver modulos/regras).
Sem agente é conversa pura; agente sem regra não tem limite nenhum.
"""

import json
import time
from concurrent.futures import ThreadPoolExecutor

from atenaspy.modulos import agentes, catalogo
from atenaspy.nucleo import anexos_agente, config, sessoes, stream

# Campos que o provedor aceita numa mensagem. O arquivo da sessão guarda mais
# que isso (raciocínio, duração, uso): esse extra não pode ir para a API.
CAMPOS_DA_API = ("role", "content", "tool_calls", "tool_call_id", "name")
MAX_PARALELAS = 8


def _para_api(mensagens):
    """Cópia das mensagens só com o que a API conhece (tira `raciocinio`)."""
    saida = []
    for mensagem in mensagens:
        item = {chave: valor for chave, valor in mensagem.items() if chave in CAMPOS_DA_API}
        anexos_agente.acrescentar_historico(item, mensagem.get("anexos"))
        saida.append(item)
    return saida


def _imagem(anexo):
    """Anexo que a API recebe como imagem (data URL de imagem)."""
    return (str(anexo.get("tipo") or "").startswith("image/")
            and str(anexo.get("dataUrl") or "").startswith("data:"))


def _corpo_usuario(texto, anexos):
    """Mensagem do usuário no formato da API (nome de anexo não-imagem vai no texto)."""
    limpo = str(texto or "").strip()
    linhas = anexos_agente.linhas_do_turno(anexos, _imagem)
    if linhas:
        limpo = (limpo + "\n" if limpo else "") + "\n".join(linhas)
    imagens = [a for a in anexos if _imagem(a)]
    if not imagens:
        return {"role": "user", "content": limpo}
    partes = [{"type": "text", "text": limpo}]
    for anexo in imagens:
        partes.append({"type": "image_url", "image_url": {"url": anexo.get("dataUrl") or ""}})
    return {"role": "user", "content": partes}


def _com_lembretes(mensagem, texto, modulos):
    """Cópia da mensagem com os lembretes das ferramentas (não vai para a sessão)."""
    recados = [m.lembrete(texto) for m in modulos.values() if hasattr(m, "lembrete")]
    recado = "\n".join(r for r in recados if r)
    if not recado:
        return mensagem
    conteudo = mensagem["content"]
    if isinstance(conteudo, list):
        conteudo = conteudo + [{"type": "text", "text": recado}]
    else:
        conteudo = (conteudo + "\n\n" if conteudo else "") + recado
    return dict(mensagem, content=conteudo)


def _ganchos(regras, nome):
    """[(módulo, params)] das regras do agente que definem o gancho `nome`."""
    tipos = catalogo.catalogo_regras()
    return [(tipos[tipo], params) for tipo, params in regras.items()
            if tipo in tipos and hasattr(tipos[tipo], nome)]


def _sistema(registro, modulos, ctx):
    """Prompt do turno: identidade do agente, frase de cada regra, projetos."""
    if not registro:
        return ""
    partes = []
    if registro["identidade"].strip():
        partes.append(registro["identidade"].strip())
    tipos = catalogo.catalogo_regras()
    for tipo, params in registro["regras"].items():
        frase = tipos[tipo].frase(params) if tipo in tipos else ""
        if frase:
            partes.append(frase)
    if registro["projetos"]:
        partes.append("Você só enxerga estes projetos do Workspace: "
                      + ", ".join(registro["projetos"]) + ".")
    for modulo in modulos.values():
        if hasattr(modulo, "contexto"):
            texto = modulo.contexto(ctx)
            if texto:
                partes.append(texto)
    return "\n\n".join(partes)


def _tokens(uso):
    try:
        total = int(uso.get("total_tokens") or 0)
        if not total:
            total = int(uso.get("prompt_tokens") or 0) + int(uso.get("completion_tokens") or 0)
        return total
    except (TypeError, ValueError, AttributeError):
        return 0


def _preparar(chamada, modulos, regras, estado, aprovar):
    """Valida a chamada e passa pelos ganchos `antes_chamada`.

    Devolve (nome, módulo, argumentos, erro); erro vazio = pode executar.
    """
    funcao = chamada.get("function") or {}
    nome = funcao.get("name") or ""
    modulo = modulos.get(nome)
    if modulo is None:
        return nome, None, None, "ferramenta nao permitida para este agente: " + nome
    try:
        args = json.loads(funcao.get("arguments") or "{}")
    except ValueError:
        return nome, modulo, None, "argumentos nao sao JSON valido"
    if not isinstance(args, dict):
        return nome, modulo, None, "argumentos devem ser um objeto"
    info = {"nome": nome, "risco": modulo.RISCO,
            "argumentos": json.dumps(args, sort_keys=True, ensure_ascii=False)}
    for regra, params in _ganchos(regras, "antes_chamada"):
        decisao = regra.antes_chamada(params, estado, info)
        if not decisao:
            continue
        if decisao.get("bloquear"):
            return nome, modulo, None, decisao["bloquear"]
        if decisao.get("aprovar"):
            if aprovar is None:
                return nome, modulo, None, ("esta chamada exige aprovacao do usuario, "
                                            "e a tela de aprovacao nao esta ligada")
            if not aprovar(decisao["aprovar"], nome, args):
                return nome, modulo, None, "o usuario recusou esta chamada"
    estado["historico"].append((nome, info["argumentos"], modulo.RISCO))
    return nome, modulo, args, ""


def _rodar(modulo, args, ctx):
    try:
        return modulo.executar(args, ctx)
    except Exception as erro:  # noqa: BLE001 - borda do sistema: falha isolada nao deve derrubar o processo
        return {"erro": str(erro)}


def _finalizar(resultado, regras):
    """(texto do resultado, imagem pendente). A imagem sai do texto e viaja à parte."""
    imagem = ""
    if isinstance(resultado, dict) and "_dataUrl" in resultado:
        resultado = dict(resultado)
        imagem = resultado.pop("_dataUrl") or ""
    texto = json.dumps(resultado, ensure_ascii=False, default=str)
    if not imagem:
        for regra, params in _ganchos(regras, "resultado"):
            texto = regra.resultado(params, texto)
    return texto, imagem


def responder(pasta_dados, ident_sessao, texto, ao_evento, agente_id="", modelo="",
              anexos=(), parar=None, fila=None, ao_evento_rede=None, aprovar=None,
              conversar=None):
    """Roda um turno completo e devolve o texto final.

    ao_evento recebe os eventos da conversa (rodada, raciocinio, delta, chamada,
    resultado, usuario, fim). `parar()` devolve True quando o turno deve parar;
    `fila()` devolve a mensagem digitada enquanto o agente respondia (ou None);
    `aprovar(pergunta, nome, argumentos)` devolve True/False (regra Aprovação).
    """
    conversar = conversar or stream.conversar
    anexos = [a for a in (anexos or ()) if isinstance(a, dict)]
    if not str(texto or "").strip() and not anexos:
        raise ValueError("mensagem vazia")

    registro = agentes.obter(agente_id) if str(agente_id or "").strip() else None
    catalogo_f = catalogo.catalogo_ferramentas()
    modulos = {nome: catalogo_f[nome]
               for nome in (registro["ferramentas"] if registro else []) if nome in catalogo_f}
    esquemas = [catalogo.esquema_ferramenta(m) for m in modulos.values()] or None
    regras = registro["regras"] if registro else {}
    alvo = config.resolver_modelo(pasta_dados, str(modelo or "").strip() or None)
    janela = int(alvo["provedor"].get("contexto") or 0)
    paralelo = any(m.paralelo(p) for m, p in _ganchos(regras, "paralelo"))
    intencoes = [m.pensamento(p) for m, p in _ganchos(regras, "pensamento")]
    extra = {"pensamento": intencoes[0]} if intencoes else {}
    limites = [m.limite(p) for m, p in _ganchos(regras, "limite")]
    ctx = {"agente": registro["id"] if registro else "",
           "casa": registro["casa"] if registro else "",
           "projetos": registro["projetos"] if registro else [],
           "limite_resultado": min(limites) if limites else None}

    anterior = sessoes.ler(pasta_dados, ident_sessao)
    sistema = _sistema(registro, modulos, ctx)
    mensagens = [{"role": "system", "content": sistema}] if sistema else []
    mensagens += _para_api(anterior["mensagens"])

    nova = {"role": "user", "content": str(texto or "").strip()}
    if anexos:
        nova["anexos"] = [anexos_agente.registro(a) for a in anexos]
    sessoes.anexar(pasta_dados, ident_sessao, nova)
    mensagens.append(_com_lembretes(_corpo_usuario(nova["content"], anexos),
                                    nova["content"], modulos))
    if registro:
        sessoes.atualizar_meta(pasta_dados, ident_sessao, agente=registro["id"])

    estado = {"rodada": 0, "chamadas": 0, "segundos": 0.0, "tokens": 0, "historico": []}
    inicio_turno = time.time()
    while True:
        if parar and parar():
            return ""
        estado["rodada"] += 1
        estado["segundos"] = time.time() - inicio_turno
        sem_ferramentas, avisos = False, []
        for regra, params in _ganchos(regras, "rodada"):
            decisao = regra.rodada(params, estado)
            if decisao:
                if decisao.get("ferramentas") is False:
                    sem_ferramentas = True
                if decisao.get("aviso"):
                    avisos.append(decisao["aviso"])
        para_chamar = (mensagens + [{"role": "user", "content": "\n".join(avisos)}]
                       if avisos else mensagens)
        final = None
        raciocinio = ""
        inicio = time.time()
        # Fronteira de rodada: a tela fecha o grupo de execuções anterior para
        # que cada chamada ao modelo tenha o seu.
        ao_evento({"tipo": "rodada"})
        for evento in conversar(alvo, para_chamar, esquemas,
                                escolha="none" if sem_ferramentas else "auto",
                                ao_evento=ao_evento_rede, cancelado=parar, **extra):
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
        estado["tokens"] += _tokens(final.get("uso") or {})

        mensagem = final["mensagem"]
        if sem_ferramentas:
            mensagem.pop("tool_calls", None)
        mensagens.append(mensagem)
        salvo = dict(mensagem)
        if raciocinio:
            salvo["raciocinio"] = raciocinio
        salvo["duracao"] = round(max(0.0, time.time() - inicio), 1)
        # Uso de cada chamada: é daqui que a faixa de uso soma a sessão.
        salvo["uso"] = final.get("uso") or {}
        salvo["janela"] = janela
        sessoes.anexar(pasta_dados, ident_sessao, salvo)

        chamadas = mensagem.get("tool_calls") or []
        if not chamadas:
            ao_evento({"tipo": "fim", "uso": final.get("uso") or {}, "janela": janela})
            # Mensagem digitada durante a resposta: o turno continua com ela.
            adicional = fila() if fila else None
            if adicional:
                ao_evento({"tipo": "usuario", "texto": adicional})
                item = {"role": "user", "content": adicional}
                mensagens.append(_com_lembretes(item, adicional, modulos))
                sessoes.anexar(pasta_dados, ident_sessao, item)
                continue
            return mensagem.get("content") or ""

        # 1) cada chamada passa pelos ganchos, em ordem (aprovações são uma por vez)
        recado = None
        planos = []
        for chamada in chamadas:
            if parar and parar():
                return ""
            if recado is None and fila:
                recado = fila()
            plano = {"chamada": chamada, "nome": "", "modulo": None, "args": None, "erro": "",
                     "pulada": recado is not None}
            if not plano["pulada"]:
                estado["chamadas"] += 1
                funcao = chamada.get("function") or {}
                ao_evento({"tipo": "chamada", "nome": funcao.get("name") or "",
                           "argumentos": funcao.get("arguments") or "",
                           "id": chamada.get("id") or ""})
                plano["nome"], plano["modulo"], plano["args"], plano["erro"] = _preparar(
                    chamada, modulos, regras, estado, aprovar)
            planos.append(plano)

        # 2) executa: ferramentas seguras seguidas rodam juntas (se a regra paralelo
        #    estiver ligada); o resto, uma por vez. Cada resposta é registrada
        #    assim que o grupo termina, sempre na ordem original.
        imagens = []

        def registrar(plano, resultado):
            identificador = plano["chamada"].get("id") or ""
            if plano["pulada"]:
                conteudo = json.dumps({"erro": "pulada: o usuario enviou uma mensagem"},
                                      ensure_ascii=False)
            else:
                conteudo, imagem = _finalizar(resultado, regras)
                if imagem:
                    caminho = resultado.get("caminho", "") if isinstance(resultado, dict) else ""
                    imagens.append({"role": "user", "content": [
                        {"type": "text", "text": "[imagem aberta: %s]" % caminho},
                        {"type": "image_url", "image_url": {"url": imagem}}]})
                ao_evento({"tipo": "resultado", "nome": plano["nome"], "id": identificador,
                           "resultado": conteudo[:400]})
            item = {"role": "tool", "tool_call_id": identificador, "content": conteudo}
            mensagens.append(item)
            sessoes.anexar(pasta_dados, ident_sessao, item)

        def roda_agora(plano):
            return not plano["pulada"] and not plano["erro"]

        i = 0
        while i < len(planos):
            if parar and parar():
                return ""
            plano = planos[i]
            if not roda_agora(plano):
                registrar(plano, {"erro": plano["erro"]})
                i += 1
                continue
            grupo = [i]
            if paralelo and plano["modulo"].PARALELA:
                j = i + 1
                while (j < len(planos) and roda_agora(planos[j])
                       and planos[j]["modulo"].PARALELA and len(grupo) < MAX_PARALELAS):
                    grupo.append(j)
                    j += 1
            if len(grupo) > 1:
                with ThreadPoolExecutor(max_workers=len(grupo)) as pool:
                    saidas = list(pool.map(
                        lambda k: _rodar(planos[k]["modulo"], planos[k]["args"], ctx), grupo))
            else:
                saidas = [_rodar(plano["modulo"], plano["args"], ctx)]
            for k, saida in zip(grupo, saidas):
                registrar(planos[k], saida)
            i = grupo[-1] + 1
        # A imagem não cabe no resultado da ferramenta: vai como mensagem de
        # usuário DEPOIS de todos os resultados do passo (a API exige as
        # respostas das ferramentas coladas na mensagem que as pediu).
        mensagens.extend(imagens)

        if recado is None and fila:
            recado = fila()
        if recado is not None:
            ao_evento({"tipo": "usuario", "texto": recado})
            item = {"role": "user", "content": recado}
            mensagens.append(_com_lembretes(item, recado, modulos))
            sessoes.anexar(pasta_dados, ident_sessao, item)
