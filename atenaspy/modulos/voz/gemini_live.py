"""Tipo de voz Gemini Live (speech to speech), conforme a documentação medida.

Fonte lida em 2026-12-22 (workspace/live-interactions.md, copiado de
https://aistudio.google.com/docs/live-api/live-interactions.md):

- WebSocket: `wss://generativelanguage.googleapis.com/v1beta/interactions/live`
- Entrada: PCM 16 kHz, 16 bits, mono, em base64 (`audio/pcm;rate=16000`)
- Saída: PCM 24 kHz em base64
- Eventos de entrada: `input.audio.append`
- Eventos de saída: `output.audio.append`, `output.audio.stop`,
  `interaction.status_update` (idle), `output.interrupted`
- Na criação: `store: false` obrigatório, `system_instruction`,
  `generation_config.speech_config = [{"voice": ..., "language": ...}]`,
  `generation_config.audio_config = {"input_stream", "vad_mode"}`
- A ligação é feita para o id da interação, criada antes por REST na API
  Interactions (`/v1beta/interactions`).

Medido em 2026-12-22 com a chave real: o socket aceita `x-goog-api-key`
(`Authorization: Bearer` é recusado com "invalid authentication credentials"),
o `interaction.create` é aceito e o servidor responde
`{"event_type": "interaction.created", "interaction_id": "v1_...)"}.
"""

import base64
import json

NOME = "gemini_live"
ROTULO = "Gemini Live"
ENDERECO = "wss://generativelanguage.googleapis.com/v1beta/interactions/live"
MODELOS = ("gemini-live-1", "gemini-live-duplex-1")
AUTENTICACAO = "chave"  # medida em 2026-12-22: cabecalho x-goog-api-key
# As 30 vozes "prebuilt" da tabela de /docs/speech-generation#prebuilt-voices
# (medidas em 2026-12-22). A doc do Live manda escolher por nome e mandar o
# idioma junto; "Portuguese (Brazil) pt-BR" está na tabela de idiomas
# suportados de /docs/live-api/capabilities. O Duplex 1 diz estar otimizado
# para inglês — para pt-BR vale mais o gemini-live-1.
VOZES = ("Zephyr", "Puck", "Charon", "Kore", "Fenrir", "Leda", "Orus", "Aoede",
         "Callirrhoe", "Autonoe", "Enceladus", "Iapetus", "Umbriel", "Algieba",
         "Despina", "Erinome", "Algenib", "Rasalgethi", "Laomedeia", "Achernar",
         "Alnilam", "Schedar", "Gacrux", "Pulcherrima", "Achird",
         "Zubenelgenubi", "Vindemiatrix", "Sadachbia", "Sadaltager", "Sulafat")
IDIOMA = "pt-BR"
ENTRADA = "pcm16k_mono"
SAIDA = "pcm24k_mono"


# o "source" (quem fala) vem no início da transcrição, não em cada pedaço
_FALANTES = {}


def abrir(modelo, voz, instrucoes, chave="", ferramentas=None):
    """Mensagem de abertura da sessão (campos como a documentação os nomeia)."""
    fala = {"voice": voz, "language": IDIOMA} if voz else {}
    corpo = {
        "model": modelo,
        "store": False,
        "system_instruction": instrucoes,
        "generation_config": {
            "speech_config": [fala] if fala else [],
            "audio_config": {"input_stream": "audio/pcm;rate=16000",
                             "vad_mode": "auto"},
        },
    }
    if ferramentas:
        corpo["tools"] = ferramentas
    return corpo


def evento(cru):
    """Traduz um evento do provedor para o evento interno do Atenas."""
    if not isinstance(cru, dict):
        return None
    tipo = cru.get("event_type") or ""
    if tipo == "output.audio.append":
        dados = cru.get("data") or ""
        if not dados:
            return None
        return {"tipo": "audio", "dados": base64.b64decode(dados)}
    if tipo == "output.audio.stop":
        # NAO e fim da ligacao: e o fim da fala do modelo naquele turno.
        # (em 22/12 eu tratei como fim e a ligacao morreu apos a 1a frase)
        return {"tipo": "turno"}
    if tipo in ("interaction.completed", "interaction.cancelled"):
        return {"tipo": "fim"}
    if tipo == "output.transcript.start":
        _FALANTES[cru.get("transcript_id")] = cru.get("source")
        return None
    if tipo == "output.transcript.delta":
        if cru.get("transcription_type") == "interim":
            return None
        return {"tipo": "transcricao", "texto": cru.get("text") or "",
                "de": "user" if (cru.get("source") or _FALANTES.get(
                    cru.get("transcript_id"))) == "user" else "assistant"}
    if tipo == "output.interrupted":
        return {"tipo": "interrompido"}
    if tipo == "function_call":
        argumentos = cru.get("arguments") or ""
        if not isinstance(argumentos, str):
            argumentos = json.dumps(argumentos, ensure_ascii=False)
        return {"tipo": "chamada", "nome": cru.get("name") or "", "argumentos": argumentos,
                "id": cru.get("call_id") or cru.get("id") or ""}
    if tipo == "interaction.requires_reconnection":
        return {"tipo": "reconectar"}
    if tipo == "error":
        falha = cru.get("error") or {}
        texto = falha.get("message") if isinstance(falha, dict) else str(falha)
        return {"tipo": "erro", "texto": texto or "erro do provedor"}
    if tipo == "interaction.status_update" and cru.get("status") == "failed":
        return {"tipo": "erro", "texto": "o Gemini encerrou a conversa com falha"}
    return None
