"""Uma linha no log a cada envio ao provedor, lida da requisição já pronta.

Só contagens e campos de raciocínio: nada de chave nem de texto da conversa.
"""

import json
import logging

logger = logging.getLogger(__name__)


def linha(cartao, corpo):
    """Resumo do que vai no corpo."""
    mensagens = corpo.get("messages") or []
    pensados = [m.get("reasoning_content") or m.get("reasoning_details") for m in mensagens]
    pensados = [p for p in pensados if p]
    letras = sum(len(p if isinstance(p, str) else json.dumps(p, ensure_ascii=False))
                 for p in pensados)
    assinaturas = sum(1 for m in mensagens for c in m.get("tool_calls") or []
                      if c.get("extra_content"))
    esforco = (corpo.get("reasoning_effort")
               or (corpo.get("reasoning") or {}).get("effort")
               or ("desligado" if (corpo.get("thinking") or {}).get("type") == "disabled"
                   or (corpo.get("reasoning") or {}).get("enabled") is False else "padrão"))
    return ("envio %s · %s | esforço: %s | ferramentas: %s | "
            "raciocínio devolvido: %d mensagens (%d caracteres) | assinaturas: %d"
            % (cartao, corpo.get("model"), esforco, "sim" if corpo.get("tools") else "não",
               len(pensados), letras, assinaturas))


def registrar(cartao, corpo):
    logger.info(linha(cartao, corpo))
