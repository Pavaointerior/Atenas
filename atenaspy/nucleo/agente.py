"""Agente do Atenas: conversa com as ferramentas reais do app.

O modo do agente decide o que ele pode fazer (igual ao UruChat):
    minimo → só conversa
    medio  → listar e ler
    total  → listar, ler, gravar e executar
Se houver projetos vinculados, as ferramentas de arquivo só enxergam
`workspace/<projeto>/...`.
"""

import json

from atenaspy import ferramentas
from atenaspy.nucleo import agentes, config, sessoes, stream

LIMITE_RESULTADO = 8000
RODADAS = 6

SISTEMA = (
    "Você é o agente do Atenas, um app que roda dentro de um APK no Android. "
    "Você opera o próprio aplicativo pelas ferramentas disponíveis: listar e ler "
    "arquivos, gravar arquivos e executar comandos de shell no sandbox do app. "
    "Caminhos são relativos à raiz do app (www/ é o front-end, atenaspy/ é o "
    "servidor). Antes de alterar código, leia o arquivo. Depois de gravar um "
    ".py, avise que é preciso limpar .pyc e reiniciar o app. "
    "Responda em português do Brasil, de forma curta e direta."
)

FERRAMENTAS = [
    {"type": "function", "function": {
        "name": "listar",
        "description": "Lista arquivos e pastas de um diretório do app.",
        "parameters": {"type": "object", "properties": {
            "dir": {"type": "string", "description": "pasta relativa à raiz; vazio = raiz"}},
            "required": []}}},
    {"type": "function", "function": {
        "name": "ler",
        "description": "Lê um arquivo de texto do app.",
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
]


def _dentro_de_projetos(caminho, projetos):
    if not projetos or "raiz" in projetos:
        return True
    texto = str(caminho or "").strip().lstrip("/")
    return any(texto == "workspace/" + p or texto.startswith("workspace/" + p + "/")
               for p in projetos)


def executar_ferramenta(nome, argumentos, permitidas=(), projetos=()):
    """Executa uma ferramenta respeitando o modo e os projetos do agente."""
    if nome not in permitidas:
        raise ValueError("ferramenta nao permitida neste modo: " + str(nome))
    try:
        dados = json.loads(argumentos or "{}")
    except ValueError:
        raise ValueError("argumentos nao sao JSON valido")
    if not isinstance(dados, dict):
        raise ValueError("argumentos devem ser um objeto")

    if nome == "listar":
        alvo = str(dados.get("dir") or "")
        if not _dentro_de_projetos(alvo, projetos):
            raise ValueError("fora dos projetos do agente: " + alvo)
        resultado = ferramentas.listar({"dir": [alvo]})
    elif nome == "ler":
        alvo = str(dados.get("caminho") or "")
        if not _dentro_de_projetos(alvo, projetos):
            raise ValueError("fora dos projetos do agente: " + alvo)
        resultado = ferramentas.ler({"caminho": [alvo]})
    elif nome == "gravar":
        alvo = str(dados.get("caminho") or "")
        if not _dentro_de_projetos(alvo, projetos):
            raise ValueError("fora dos projetos do agente: " + alvo)
        resultado = ferramentas.gravar({}, {
            "caminho": alvo, "conteudo": dados.get("conteudo")})
    elif nome == "executar":
        resultado = ferramentas.executar_shell(dados.get("cmd"),
                                              prazo=dados.get("prazo") or 20)
    else:
        raise ValueError("ferramenta desconhecida: " + str(nome))

    texto = json.dumps(resultado, ensure_ascii=False)
    if len(texto) > LIMITE_RESULTADO:
        texto = texto[:LIMITE_RESULTADO] + "...(truncado)"
    return texto


def _sistema(agente):
    partes = [SISTEMA]
    if agente:
        if agente["identidade"].strip():
            partes.append("Sua identidade:\n" + agente["identidade"].strip())
        partes.append("Modo: %s. Ferramentas: %s." % (
            agente["modo"],
            ", ".join(agentes.ferramentas_do_modo(agente["modo"])) or "nenhuma"))
        if agente["projetos"]:
            partes.append("Você só enxerga estes projetos do Workspace: "
                          + ", ".join(agente["projetos"]) + ".")
    return "\n\n".join(partes)


def responder(pasta_dados, ident_sessao, texto, ao_evento, agente_id=""):
    """Roda um turno completo. ao_evento recebe delta, chamada, resultado e fim."""
    if not str(texto or "").strip():
        raise ValueError("mensagem vazia")
    agente = agentes.obter(pasta_dados, agente_id) if str(agente_id or "").strip() else None
    alvo = config.resolver_modelo(pasta_dados, agente["modelo"] if agente else None)
    permitidas = agentes.ferramentas_do_modo(agente["modo"] if agente else "total")
    projetos_agente = agente["projetos"] if agente else []
    esquemas = [f for f in FERRAMENTAS if f["function"]["name"] in permitidas] or None

    anterior = sessoes.ler(pasta_dados, ident_sessao)
    mensagens = [{"role": "system", "content": _sistema(agente)}]
    mensagens += anterior["mensagens"]
    nova = {"role": "user", "content": str(texto).strip()}
    mensagens.append(nova)
    sessoes.anexar(pasta_dados, ident_sessao, nova)
    if agente:
        sessoes.atualizar_meta(pasta_dados, ident_sessao, agente=agente["id"])

    for _ in range(max(1, RODADAS)):
        final = None
        for evento in stream.conversar(alvo, mensagens, esquemas):
            if evento["tipo"] == "delta":
                ao_evento({"tipo": "delta", "texto": evento["texto"]})
            else:
                final = evento
        if final is None:
            raise ValueError("o provedor nao respondeu")

        mensagem = final["mensagem"]
        mensagens.append(mensagem)
        sessoes.anexar(pasta_dados, ident_sessao, mensagem)
        chamadas = mensagem.get("tool_calls") or []
        if not chamadas:
            ao_evento({"tipo": "fim", "uso": final.get("uso") or {}})
            return mensagem.get("content") or ""

        for chamada in chamadas:
            funcao = chamada.get("function") or {}
            nome = funcao.get("name") or ""
            ao_evento({"tipo": "chamada", "nome": nome,
                       "argumentos": funcao.get("arguments") or ""})
            try:
                resultado = executar_ferramenta(
                    nome, funcao.get("arguments"), permitidas, projetos_agente)
            except Exception as erro:
                resultado = json.dumps({"erro": str(erro)}, ensure_ascii=False)
            ao_evento({"tipo": "resultado", "nome": nome, "resultado": resultado[:400]})
            item = {"role": "tool", "tool_call_id": chamada.get("id") or "",
                    "content": resultado}
            mensagens.append(item)
            sessoes.anexar(pasta_dados, ident_sessao, item)

    ao_evento({"tipo": "fim", "uso": {}})
    return ""
