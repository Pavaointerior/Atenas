"""Agente do Atenas: conversa com ferramentas reais do app.

As ferramentas são as mesmas funções que a interface usa (`ferramentas.py`):
listar, ler, gravar e executar. O laço é curto de propósito — no máximo
`max_rodadas` idas ao provedor — e cada passo é transmitido à interface.
"""

import json

from atenaspy import ferramentas
from atenaspy.nucleo import config, sessoes, stream

LIMITE_RESULTADO = 8000
RODADAS_PADRAO = 6

SISTEMA = (
    "Você é o agente do Atenas, um app que roda dentro de um APK no Android. "
    "Você opera o próprio aplicativo pelas ferramentas: listar e ler arquivos, "
    "gravar arquivos e executar comandos de shell no sandbox do app. "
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


def executar_ferramenta(nome, argumentos):
    """Executa uma ferramenta e devolve o resultado já em texto."""
    try:
        dados = json.loads(argumentos or "{}")
    except ValueError:
        raise ValueError("argumentos nao sao JSON valido")
    if not isinstance(dados, dict):
        raise ValueError("argumentos devem ser um objeto")
    if nome == "listar":
        resultado = ferramentas.listar({"dir": [str(dados.get("dir") or "")]})
    elif nome == "ler":
        resultado = ferramentas.ler({"caminho": [str(dados.get("caminho") or "")]})
    elif nome == "gravar":
        resultado = ferramentas.gravar({}, {
            "caminho": dados.get("caminho"), "conteudo": dados.get("conteudo")})
    elif nome == "executar":
        resultado = ferramentas.executar_shell(
            dados.get("cmd"), prazo=dados.get("prazo") or 20)
    else:
        raise ValueError("ferramenta desconhecida: " + str(nome))
    texto = json.dumps(resultado, ensure_ascii=False)
    if len(texto) > LIMITE_RESULTADO:
        texto = texto[:LIMITE_RESULTADO] + "...(truncado)"
    return texto


def _sistema(pasta_dados):
    extra = (config.ler(pasta_dados).get("agente") or {}).get("instrucoes") or ""
    return SISTEMA + (("\n\nInstruções do usuário:\n" + extra) if extra.strip() else "")


def responder(pasta_dados, ident_sessao, texto, ao_evento, provedor_id=""):
    """Roda um turno completo. ao_evento recebe dicts: delta, chamada, resultado, fim."""
    if not str(texto or "").strip():
        raise ValueError("mensagem vazia")
    cfg = config.ler(pasta_dados)
    ident = provedor_id or cfg.get("ativo") or ""
    if not ident:
        raise ValueError("nenhum provedor ativo: cadastre em API")
    max_rodadas = int((cfg.get("agente") or {}).get("max_rodadas") or RODADAS_PADRAO)

    anterior = sessoes.ler(pasta_dados, ident_sessao)
    mensagens = [{"role": "system", "content": _sistema(pasta_dados)}]
    mensagens += anterior["mensagens"]
    nova = {"role": "user", "content": str(texto).strip()}
    mensagens.append(nova)
    sessoes.anexar(pasta_dados, ident_sessao, nova)

    for _ in range(max(1, min(12, max_rodadas))):
        final = None
        for evento in stream.conversar(pasta_dados, ident, mensagens, FERRAMENTAS):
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
                resultado = executar_ferramenta(nome, funcao.get("arguments"))
            except Exception as erro:
                resultado = json.dumps({"erro": str(erro)}, ensure_ascii=False)
            ao_evento({"tipo": "resultado", "nome": nome, "resultado": resultado[:400]})
            item = {"role": "tool", "tool_call_id": chamada.get("id") or "",
                    "content": resultado}
            mensagens.append(item)
            sessoes.anexar(pasta_dados, ident_sessao, item)

    ao_evento({"tipo": "fim", "uso": {}})
    return ""
