"""Ferramenta web_baixar: página da internet como texto, sem abrir o navegador."""

import html
import ipaddress
import re
import socket
import urllib.parse
import urllib.request

NOME = "web_baixar"
CATEGORIA = "Web"
DESCRICAO = ("Baixa uma página da internet (http ou https) e devolve o texto dela, sem abrir o "
             "navegador. Página longa vem em partes: se trouxer `proximo`, chame de novo com "
             "inicio=<proximo>. Não abre endereços locais.")
PARAMETROS = {"type": "object", "properties": {
    "url": {"type": "string"},
    "inicio": {"type": "integer", "description": "posição (em caracteres) onde começar; padrão 0"}},
    "required": ["url"]}
PARALELA = True
RISCO = "leitura"
LIMITE_BYTES = 2 * 1024 * 1024
PAGINA = 8000
TIPOS_TEXTO = ("application/json", "application/xml")


def _publico(url):
    """Recusa o que não é http(s) ou aponta para a própria máquina ou rede privada."""
    partes = urllib.parse.urlsplit(url)
    if partes.scheme not in ("http", "https") or not partes.hostname:
        raise ValueError("so enderecos http e https")
    for info in socket.getaddrinfo(partes.hostname, partes.port or 443, proto=socket.IPPROTO_TCP):
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise ValueError("endereco local ou privado nao e permitido")


class _Redireciona(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, novo):
        _publico(novo)
        return super().redirect_request(req, fp, code, msg, headers, novo)


def _limpar(pagina):
    pagina = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", pagina)
    pagina = re.sub(r"(?s)<!--.*?-->", " ", pagina)
    pagina = re.sub(r"(?i)</?(p|div|br|li|ul|ol|tr|h[1-6]|section|article|header|footer)\b[^>]*>",
                    "\n", pagina)
    pagina = html.unescape(re.sub(r"(?s)<[^>]+>", " ", pagina))
    linhas = (re.sub(r"[ \t]+", " ", linha).strip() for linha in pagina.split("\n"))
    return "\n".join(linha for linha in linhas if linha)


def executar(args, ctx):
    url = str(args.get("url") or "").strip()
    if not url:
        raise ValueError("campo 'url' obrigatorio")
    if "://" not in url:
        url = "https://" + url
    _publico(url)
    pedido = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Atenas)"})
    with urllib.request.build_opener(_Redireciona).open(pedido, timeout=20) as resposta:
        bruto = resposta.read(LIMITE_BYTES + 1)
        tipo = resposta.headers.get_content_type()
        charset = resposta.headers.get_content_charset() or "utf-8"
        final = resposta.geturl()
    if len(bruto) > LIMITE_BYTES:
        raise ValueError("pagina maior que 2 MB")
    if not (tipo.startswith("text/") or tipo in TIPOS_TEXTO):
        raise ValueError("tipo nao suportado: " + tipo)
    texto = bruto.decode(charset, errors="replace")
    if tipo == "text/html":
        texto = _limpar(texto)
    inicio = max(0, int(args.get("inicio") or 0))
    limite = int(ctx.get("limite_resultado") or PAGINA)
    fim = min(len(texto), inicio + max(500, limite - 300))
    dados = {"url": final, "total": len(texto), "inicio": inicio, "texto": texto[inicio:fim]}
    if fim < len(texto):
        dados["proximo"] = fim
    return dados
