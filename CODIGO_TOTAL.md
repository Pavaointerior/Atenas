# Atenas - codigo-fonte total

Consolidado gerado do disco em **2026-12-11 00:39**: somente o codigo-fonte do app,
sem testes, sem estado local e sem documentacao.

Cada arquivo aparece inteiro, com o caminho relativo a raiz do app.

## O que ficou de fora

- `tests/` - suite de testes, nao e codigo do app.
- `.gitignore` e `LEIA-ME.md` - metadados e documentacao.
- `dados/` - `token`, `segredos.json` (chaves de API), `config.json`, `atenas.log`, `run*.log`, `sessoes/`, `agentes/`, `backups/`.
- `workspace/`, `bin/`, `.buildozer/`, `.git/`, `__pycache__/`, `*.pyc`, `*.apk`, `*.keystore`, `*.pem`.
- `CODIGO_TOTAL.md` (este arquivo).

Todos continuam intactos no disco; ficaram de fora apenas desta copia.

## Indice

56 arquivos, 4565 linhas de codigo.

**1. Entrada**

- `main.py`

**2. Nucleo**

- `atenaspy/nucleo/__init__.py`
- `atenaspy/nucleo/agente.py`
- `atenaspy/nucleo/agentes.py`
- `atenaspy/nucleo/backup.py`
- `atenaspy/nucleo/caminhos.py`
- `atenaspy/nucleo/config.py`
- `atenaspy/nucleo/projetos.py`
- `atenaspy/nucleo/provedor.py`
- `atenaspy/nucleo/runtime.py`
- `atenaspy/nucleo/seguranca.py`
- `atenaspy/nucleo/sessoes.py`
- `atenaspy/nucleo/stream.py`
- `atenaspy/nucleo/tls.py`

**3. Rotas HTTP**

- `atenaspy/rotas/__init__.py`
- `atenaspy/rotas/agentes.py`
- `atenaspy/rotas/arquivos.py`
- `atenaspy/rotas/chat.py`
- `atenaspy/rotas/estatico.py`
- `atenaspy/rotas/provedores.py`
- `atenaspy/rotas/sistema.py`
- `atenaspy/rotas/terminal.py`

**4. Fachada e servidor**

- `atenaspy/__init__.py`
- `atenaspy/ferramentas.py`
- `atenaspy/servidor.py`

**5. Front-end (www)**

- `www/app.js`
- `www/backend.html`
- `www/chat.html`
- `www/config.html`
- `www/estilo.css`
- `www/frontend.html`
- `www/index.html`
- `www/navegador.html`
- `www/terminal.html`
- `www/workspace.html`
- `www/css/base.css`
- `www/icones/backend.svg`
- `www/icones/chat.svg`
- `www/icones/config.svg`
- `www/icones/frontend.svg`
- `www/icones/navegador.svg`
- `www/icones/terminal.svg`
- `www/icones/workspace.svg`
- `www/js/api.js`
- `www/js/arquivos.js`
- `www/js/backend.js`
- `www/js/chat.js`
- `www/js/config.js`
- `www/js/frontend.js`
- `www/js/inicio.js`
- `www/js/navegador.js`
- `www/js/terminal.js`
- `www/js/workspace.js`

**6. Build e CI**

- `buildozer.spec`
- `.github/workflows/apk.yml`
- `tools/corrige_buildozer.py`


---

# 1. Entrada

## `main.py`

```python
#!/usr/bin/env python3
"""Atenas — entrada única, no Termux/desktop e dentro do APK.

Termux/desktop:  sobe o servidor e bloqueia (Ctrl+C encerra).
APK:             sobe o servidor em thread e aponta a WebView do
                 python-for-android para a URL com token — é o que faz a
                 página nascer já autenticada.

    python main.py             # 127.0.0.1:5002
    python main.py --porta 0   # porta livre, escolhida pelo sistema
"""

import argparse
import logging
import os
import threading
import time

from atenaspy.servidor import HOST, PORTA_PADRAO, subir

def preparar_workspace():
    """Remove o formato antigo (workspace/Atenas com atalhos), se existir."""
    from atenaspy.nucleo import projetos

    if projetos.limpar_atalhos_antigos():
        logging.info("workspace/Atenas (atalhos) removido")
    return projetos.listar()


def configurar_tls():
    """Aponta as variáveis de CA antes de qualquer chamada HTTPS."""
    from atenaspy.nucleo import tls

    return tls.configurar_ambiente()


def configurar_log():
    """Log em dados/atenas.log: é a única janela do que acontece no APK."""
    from atenaspy.nucleo import caminhos

    pasta = caminhos.dados()
    os.makedirs(pasta, exist_ok=True)
    logging.basicConfig(
        filename=os.path.join(pasta, "atenas.log"),
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )


def no_android():
    """Verdadeiro quando roda dentro do APK gerado pelo python-for-android."""
    return bool(os.environ.get("ANDROID_ARGUMENT") or os.environ.get("ANDROID_PRIVATE"))


def abrir_webview(url, tentativas=5, intervalo=1.0):
    """Pede ao Java que carregue a URL com token na WebView do p4a.

    `PythonActivity.loadUrl` é `static` e já agenda a troca na thread de UI —
    não é preciso Runnable nem runOnUiThread. Repetimos algumas vezes porque o
    `WebViewLoader` do bootstrap carrega `http://127.0.0.1:<porta>/` sem token
    em paralelo e pode sobrescrever a nossa URL.
    """
    from jnius import autoclass

    atividade = autoclass("org.kivy.android.PythonActivity")
    for _ in range(tentativas):
        atividade.loadUrl(url)
        time.sleep(intervalo)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Atenas")
    ap.add_argument("--porta", type=int, default=PORTA_PADRAO)
    ap.add_argument("--host", default=HOST)
    args = ap.parse_args(argv)
    configurar_log()
    configurar_tls()
    preparar_workspace()

    try:
        servidor, url = subir(args.porta, args.host)
    except OSError as erro:
        print("Não consegui abrir %s:%d (%s)." % (args.host, args.porta, erro), flush=True)
        return 1

    porta = servidor.server_address[1]
    print("Atenas vivo em %s:%d" % (args.host, porta), flush=True)
    logging.info("Atenas vivo em %s:%d", args.host, porta)
    try:
        if no_android():
            threading.Thread(target=servidor.serve_forever, daemon=True).start()
            if porta != PORTA_PADRAO:
                print("[atenas] aviso: a WebView espera a porta %d (p4a.port)."
                      % PORTA_PADRAO, flush=True)
            try:
                abrir_webview(url)
            except Exception as erro:  # jnius ausente ou WebView indisponível
                print("[atenas] nao consegui abrir a WebView: %s" % erro, flush=True)
                print("Abra manualmente:", flush=True)
                print(url, flush=True)
            try:
                threading.Event().wait()
            except KeyboardInterrupt:
                print("\nAtenas encerrado.", flush=True)
        else:
            print("Abra (a URL já leva o token e deixa o cookie):", flush=True)
            print(url, flush=True)
            try:
                servidor.serve_forever()
            except KeyboardInterrupt:
                print("\nAtenas encerrado.", flush=True)
    finally:
        servidor.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```


---

# 2. Nucleo

## `atenaspy/nucleo/__init__.py`

```python
"""Núcleo do Atenas: o que não é rota HTTP (segurança, config, storage)."""
```


## `atenaspy/nucleo/agente.py`

```python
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
```


## `atenaspy/nucleo/agentes.py`

```python
"""Agentes: nome, identidade, modelo, modo e projetos vinculados.

Espelha o UruChat: cada agente é uma pasta com `agente.json`; a identidade é
texto curto que entra em toda mensagem. O modo decide quais ferramentas o
agente pode usar:

    minimo → nenhuma (só conversa)
    medio  → listar, ler
    total  → listar, ler, gravar, executar
"""

import json
import os
import re
import shutil
import time

from atenaspy.nucleo import config, projetos

MODOS = ("minimo", "medio", "total")
FERRAMENTAS_POR_MODO = {
    "minimo": (),
    "medio": ("listar", "ler"),
    "total": ("listar", "ler", "gravar", "executar"),
}
PADRAO_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,29}$")
LIMITE_IDENTIDADE = 8000


def _raiz(pasta_dados):
    return os.path.join(pasta_dados, "agentes")


def _id_de(nome):
    return re.sub(r"[^a-z0-9]+", "-", str(nome or "").lower()).strip("-")[:30] or "agente"


def _pasta(pasta_dados, ident):
    if not PADRAO_ID.match(str(ident or "")):
        raise ValueError("id de agente invalido: " + str(ident))
    return os.path.join(_raiz(pasta_dados), ident)


def _ler(caminho):
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        return dados if isinstance(dados, dict) else {}
    except (OSError, ValueError):
        return {}


def _gravar(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    temporario = caminho + ".tmp"
    with open(temporario, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=2)
        arquivo.write("\n")
    os.replace(temporario, caminho)


def normalizar(registro):
    return {
        "id": registro.get("id", ""),
        "nome": registro.get("nome", ""),
        "identidade": registro.get("identidade", ""),
        "modelo": registro.get("modelo", ""),
        "modo": registro.get("modo") if registro.get("modo") in MODOS else "minimo",
        "projetos": [p for p in (registro.get("projetos") or []) if isinstance(p, str)],
    }


def listar(pasta_dados):
    raiz = _raiz(pasta_dados)
    if not os.path.isdir(raiz):
        return []
    itens = []
    for nome in sorted(os.listdir(raiz)):
        if nome.startswith(".") or not PADRAO_ID.match(nome):
            continue
        registro = normalizar(_ler(os.path.join(raiz, nome, "agente.json")))
        if not registro["id"]:
            registro["id"] = nome
        itens.append(registro)
    return sorted(itens, key=lambda item: item["nome"].lower())


def obter(pasta_dados, ident):
    if not PADRAO_ID.match(str(ident or "")):
        raise ValueError("id de agente invalido: " + str(ident))
    caminho = os.path.join(_pasta(pasta_dados, ident), "agente.json")
    if not os.path.isfile(caminho):
        raise FileNotFoundError("agente nao encontrado: " + str(ident))
    registro = normalizar(_ler(caminho))
    registro["id"] = ident
    return registro


def salvar(pasta_dados, corpo):
    nome = str(corpo.get("nome") or "").strip()
    if not nome:
        raise ValueError("de um nome ao agente")
    modo = str(corpo.get("modo") or "minimo")
    if modo not in MODOS:
        raise ValueError("modo invalido: use minimo, medio ou total")
    identidade = str(corpo.get("identidade") or "")[:LIMITE_IDENTIDADE]

    modelo = str(corpo.get("modelo") or "").strip()
    disponiveis = {item["valor"] for item in config.modelos_disponiveis(pasta_dados)}
    if not disponiveis:
        raise ValueError("nenhum modelo cadastrado: salve um provedor primeiro")
    if not modelo:
        raise ValueError("escolha um modelo para o agente")
    if modelo not in disponiveis:
        raise ValueError("modelo nao cadastrado no provedor: " + modelo)

    vinculados = corpo.get("projetos") or []
    if isinstance(vinculados, str):
        vinculados = [p for p in re.split(r"[,\n]+", vinculados) if p.strip()]
    existentes = set(projetos.listar())
    limpos = []
    for projeto in vinculados:
        projeto = str(projeto).strip()
        if projeto and projeto not in existentes:
            raise ValueError("projeto nao existe no Workspace: " + projeto)
        if projeto and projeto not in limpos:
            limpos.append(projeto)

    ident_atual = str(corpo.get("id") or "").strip().lower()
    registros = listar(pasta_dados)
    repetido = [r for r in registros
                if r["id"] != ident_atual and r["nome"].lower() == nome.lower()]
    if repetido:
        raise ValueError("ja existe um agente com esse nome")

    if ident_atual:
        atual = obter(pasta_dados, ident_atual)
        ident = ident_atual
    else:
        atual = None
        ident = _id_de(nome)
    usados = {r["id"] for r in registros if r["id"] != ident_atual}
    base, n = ident, 2
    while ident in usados:
        ident, n = "%s-%d" % (base, n), n + 1

    registro = normalizar({
        "id": ident, "nome": nome, "identidade": identidade,
        "modelo": modelo, "modo": modo, "projetos": limpos,
    })
    _gravar(os.path.join(_pasta(pasta_dados, ident), "agente.json"), registro)
    if atual and atual["id"] != ident:
        shutil.rmtree(_pasta(pasta_dados, atual["id"]), ignore_errors=True)
    return registro


def apagar(pasta_dados, ident):
    pasta = _pasta(pasta_dados, ident)
    if not os.path.isdir(pasta):
        raise FileNotFoundError("agente nao encontrado: " + str(ident))
    lixeira = os.path.join(_raiz(pasta_dados), ".lixeira")
    os.makedirs(lixeira, exist_ok=True)
    destino = os.path.join(lixeira, "%s-%d" % (ident, int(time.time() * 1000)))
    shutil.move(pasta, destino)
    return {"apagado": ident}


def ferramentas_do_modo(modo):
    return FERRAMENTAS_POR_MODO.get(modo if modo in MODOS else "minimo", ())
```


## `atenaspy/nucleo/backup.py`

```python
"""Cópias de segurança antes de gravar.

Um arquivo salvo com erro de sintaxe pode impedir o app de abrir; sem uma
cópia anterior a interface não teria caminho de volta. Cada arquivo guarda as
últimas LIMITE versões em dados/backups/<mesmo caminho relativo>.
"""

import os
import shutil
import time

LIMITE = 20


def _marca():
    agora = time.time()
    return "%s-%03d" % (
        time.strftime("%Y%m%d-%H%M%S", time.localtime(agora)),
        int(agora * 1000) % 1000,
    )


def guardar(alvo, raiz, pasta_backups, limite=LIMITE):
    """Copia `alvo` para backups e poda os antigos. Devolve o caminho da cópia."""
    if not os.path.isfile(alvo):
        return None
    relativo = os.path.relpath(alvo, raiz)
    pasta = os.path.join(pasta_backups, os.path.dirname(relativo))
    os.makedirs(pasta, exist_ok=True)
    nome = "%s-%s" % (_marca(), os.path.basename(relativo))
    destino = os.path.join(pasta, nome)
    shutil.copy2(alvo, destino)
    sufixo = os.path.basename(relativo)
    antigos = sorted(n for n in os.listdir(pasta) if n.endswith(sufixo))
    for velho in antigos[:-limite]:
        try:
            os.remove(os.path.join(pasta, velho))
        except OSError:
            pass
    return destino


def listar(caminho_relativo, pasta_backups):
    """Nomes das cópias de um arquivo, da mais antiga para a mais nova."""
    pasta = os.path.join(pasta_backups, os.path.dirname(caminho_relativo))
    if not os.path.isdir(pasta):
        return []
    sufixo = os.path.basename(caminho_relativo)
    return sorted(n for n in os.listdir(pasta) if n.endswith(sufixo))


def restaurar(caminho_relativo, nome_copia, alvo, pasta_backups):
    """Volta uma cópia para o lugar. Levanta FileNotFoundError se não existir."""
    if nome_copia not in listar(caminho_relativo, pasta_backups):
        raise FileNotFoundError("copia nao encontrada: " + str(nome_copia))
    origem = os.path.join(pasta_backups, os.path.dirname(caminho_relativo), nome_copia)
    os.makedirs(os.path.dirname(alvo), exist_ok=True)
    shutil.copy2(origem, alvo)
    return alvo
```


## `atenaspy/nucleo/caminhos.py`

```python
"""Diretórios do Atenas em cada ambiente.

No Termux/desktop a raiz é a pasta do projeto. Dentro do APK o código é
copiado para o diretório privado do app (`filesDir`), que é gravável — é por
isso que a edição feita na interface sobrevive entre umaberturas do app.
"""

import os

# <raiz>/atenaspy/nucleo/caminhos.py
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Nada aqui dentro pode ser lido ou gravado pela interface.
PROTEGIDOS = (("dados", "token"),)


class CaminhoInvalido(Exception):
    """Caminho fora da raiz do app ou em área protegida."""


def raiz():
    return RAIZ


def sub(nome):
    return os.path.join(RAIZ, nome)


def www():
    return sub("www")


def dados():
    return sub("dados")


def workspace():
    return sub("workspace")


def backups():
    return sub("dados/backups")


def garantir():
    """Cria www/, dados/ e workspace/ e devolve o mapa de caminhos."""
    mapa = {"raiz": RAIZ, "www": www(), "dados": dados(),
            "workspace": workspace(), "backups": backups()}
    for caminho in mapa.values():
        os.makedirs(caminho, exist_ok=True)
    return mapa


def relativo(alvo):
    """Caminho relativo à raiz, sempre com '/' (vazio quando é a própria raiz)."""
    rel = os.path.relpath(alvo, RAIZ)
    return "" if rel == "." else rel.replace(os.sep, "/")


def resolver(pedido):
    """Caminho absoluto dentro da raiz, ou CaminhoInvalido."""
    bruto = (pedido or "").strip()
    if not bruto:
        raise CaminhoInvalido("caminho vazio")
    if bruto.startswith(("/", "\\")):
        raise CaminhoInvalido("caminho absoluto: " + pedido)
    texto = bruto.replace("\\", "/").lstrip("/")
    if "\x00" in texto:
        raise CaminhoInvalido("caminho invalido")
    base = os.path.realpath(RAIZ)
    alvo = os.path.realpath(os.path.join(base, texto))
    if alvo != base and not alvo.startswith(base + os.sep):
        raise CaminhoInvalido("fora da raiz: " + pedido)
    partes = os.path.relpath(alvo, base).split(os.sep)
    for proibido in PROTEGIDOS:
        if tuple(partes[: len(proibido)]) == proibido:
            raise CaminhoInvalido("area protegida: " + pedido)
    return alvo
```


## `atenaspy/nucleo/config.py`

```python
"""Configuração do Atenas: provedores, modelos e o modelo em uso.

Mesmo esquema do UruChat. `dados/config.json` guarda os cartões de provedor
(sem chave); `dados/segredos.json` (600) guarda a chave de cada um.

Um provedor tem: id, nome, tipo (openai|anthropic), url, modelos, max_tokens,
contexto, pensamento, formato_pensamento, temperatura e stream. O `stream`
é tri-estado: None herda, True e False forçam.
"""

import copy
import json
import os
import re

CFG_PADRAO = {"modelo": "", "provedores": []}

PROVEDOR_PADRAO = {
    "id": "", "nome": "", "tipo": "openai", "url": "", "modelos": [],
    "max_tokens": 8192, "contexto": 128000, "pensamento": True,
    "formato_pensamento": "nenhum", "temperatura": None, "stream": None,
}
TIPOS = ("openai", "anthropic")
FORMATOS_PENSAMENTO = ("nenhum", "deepseek", "openrouter")


# ---------- arquivos ----------

def _ler_json(caminho, padrao):
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        return dados if isinstance(dados, dict) else copy.deepcopy(padrao)
    except (OSError, ValueError):
        return copy.deepcopy(padrao)


def _gravar_json(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    temporario = caminho + ".tmp"
    descritor = os.open(temporario, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descritor, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=2)
        arquivo.write("\n")
    os.replace(temporario, caminho)


# ---------- normalização ----------

def id_de(nome):
    return re.sub(r"[^a-z0-9]+", "-", str(nome or "").lower()).strip("-")[:30] or "provedor"


def formato_pensamento(valor):
    texto = str(valor or "").strip().lower()
    return texto if texto in FORMATOS_PENSAMENTO else "nenhum"


def temperatura_valida(valor):
    """None = padrão da API; senão 0..2 com duas casas."""
    if valor is None or str(valor).strip() == "":
        return None
    try:
        numero = float(str(valor).replace(",", "."))
    except ValueError:
        return None
    return min(2.0, max(0.0, round(numero, 2)))


def tri_estado(valor):
    """None herda; True liga; False desliga."""
    if valor is None or valor == "" or valor == "herdar":
        return None
    if isinstance(valor, bool):
        return valor
    texto = str(valor).strip().lower()
    if texto in ("1", "true", "ligado", "sim"):
        return True
    if texto in ("0", "false", "desligado", "nao", "não"):
        return False
    return None


def _modelos(valor):
    brutos = valor or []
    if isinstance(brutos, str):
        brutos = re.split(r"[,\n]+", brutos)
    lista = []
    for modelo in brutos:
        modelo = str(modelo).strip()
        if modelo and modelo not in lista:
            lista.append(modelo)
    return lista


def _migrar(provedor):
    """Aceita o formato antigo (base_url/modelo) e completa os padrões."""
    dados = copy.deepcopy(PROVEDOR_PADRAO)
    dados.update({k: v for k, v in provedor.items() if k in PROVEDOR_PADRAO or k == "base_url"})
    if not dados.get("url") and provedor.get("base_url"):
        dados["url"] = str(provedor["base_url"])
    if not dados.get("modelos") and provedor.get("modelo"):
        dados["modelos"] = [str(provedor["modelo"])]
    dados["modelos"] = _modelos(dados.get("modelos"))
    dados["tipo"] = dados.get("tipo") if dados.get("tipo") in TIPOS else "openai"
    dados["id"] = str(dados.get("id") or id_de(dados.get("nome")))
    dados["temperatura"] = temperatura_valida(dados.get("temperatura"))
    dados["stream"] = tri_estado(dados.get("stream"))
    dados["formato_pensamento"] = formato_pensamento(dados.get("formato_pensamento"))
    dados["pensamento"] = bool(dados.get("pensamento", True))
    dados.pop("base_url", None)
    return dados


# ---------- leitura e gravação ----------

def ler(pasta_dados):
    cfg = _ler_json(os.path.join(pasta_dados, "config.json"), CFG_PADRAO)
    cfg.setdefault("provedores", [])
    cfg.setdefault("modelo", "")
    cfg["provedores"] = [_migrar(p) for p in cfg["provedores"] if isinstance(p, dict)]
    if not cfg.get("modelo"):
        for provedor in cfg["provedores"]:
            if provedor["modelos"]:
                cfg["modelo"] = provedor["id"] + "/" + provedor["modelos"][0]
                break
    return cfg


def gravar(pasta_dados, cfg):
    _gravar_json(os.path.join(pasta_dados, "config.json"), cfg)


def ler_segredos(pasta_dados):
    return _ler_json(os.path.join(pasta_dados, "segredos.json"), {})


def gravar_segredos(pasta_dados, segredos):
    _gravar_json(os.path.join(pasta_dados, "segredos.json"), segredos)


# ---------- chaves ----------

def mascarar(chave):
    texto = str(chave or "")
    if not texto:
        return ""
    if len(texto) <= 8:
        return "•" * len(texto)
    return "%s%s%s" % (texto[:3], "•" * (len(texto) - 7), texto[-4:])


def chave(pasta_dados, ident):
    return ler_segredos(pasta_dados).get(ident, "")


def achar(pasta_dados, ident):
    for provedor in ler(pasta_dados)["provedores"]:
        if provedor["id"] == ident:
            return provedor
    return None


# ---------- visão pública ----------

def publico(pasta_dados, cfg=None, segredos=None):
    cfg = cfg or ler(pasta_dados)
    segredos = segredos if segredos is not None else ler_segredos(pasta_dados)
    itens = []
    for provedor in cfg["provedores"]:
        item = {k: v for k, v in provedor.items()}
        segredo = segredos.get(provedor["id"], "")
        item["tem_chave"] = bool(segredo)
        item["chave"] = mascarar(segredo)
        itens.append(item)
    return {"modelo": cfg.get("modelo", ""), "provedores": itens}


def modelos_disponiveis(pasta_dados):
    """Pares (valor 'pid/modelo', rótulo 'Nome · modelo') para o select."""
    itens = []
    for provedor in ler(pasta_dados)["provedores"]:
        for modelo in provedor["modelos"]:
            itens.append({
                "valor": provedor["id"] + "/" + modelo,
                "rotulo": provedor["nome"] + " · " + modelo,
            })
    return itens


def resolver_modelo(pasta_dados, alvo=None):
    """Devolve {provedor, modelo, chave} para 'pid/modelo' (ou o padrão)."""
    canonico = str(alvo or ler(pasta_dados).get("modelo") or "").strip()
    if not canonico:
        for provedor in ler(pasta_dados)["provedores"]:
            if provedor["modelos"]:
                canonico = provedor["id"] + "/" + provedor["modelos"][0]
                break
    if not canonico:
        raise ValueError("nenhum modelo em uso: salve um provedor com modelos")
    ident, _, modelo = canonico.partition("/")
    provedor = achar(pasta_dados, ident.strip())
    if provedor is None:
        raise ValueError("provedor do modelo nao existe: " + canonico)
    nome_modelo = modelo.strip() or (provedor["modelos"][0] if provedor["modelos"] else "")
    if not nome_modelo:
        raise ValueError("provedor sem modelos: " + ident)
    if provedor["modelos"] and nome_modelo not in provedor["modelos"]:
        raise ValueError("modelo nao cadastrado no provedor: " + canonico)
    segredo = chave(pasta_dados, ident.strip())
    if not segredo:
        raise ValueError("provedor sem chave cadastrada: " + ident)
    return {"provedor": provedor, "modelo": nome_modelo, "chave": segredo,
            "canonico": ident.strip() + "/" + nome_modelo}


# ---------- salvar / remover provedor ----------

def _id_livre(lista, base, ignorar=None):
    usados = {p["id"] for p in lista if p is not ignorar}
    ident, n = base, 2
    while ident in usados:
        ident, n = "%s-%d" % (base, n), n + 1
    return ident


def _mover_modelo(modelo, de, para):
    prefixo = de + "/"
    return para + "/" + modelo[len(prefixo):] if str(modelo).startswith(prefixo) else modelo


def salvar_provedor(pasta_dados, corpo):
    """Cria, atualiza ou remove (acao='remover'). Levanta ValueError com o motivo."""
    cfg = ler(pasta_dados)
    segredos = ler_segredos(pasta_dados)
    lista = cfg["provedores"]
    ident = str(corpo.get("id") or "").strip().lower()

    if str(corpo.get("acao") or "salvar") == "remover":
        if not any(p["id"] == ident for p in lista):
            raise FileNotFoundError("provedor nao encontrado: " + ident)
        cfg["provedores"] = [p for p in lista if p["id"] != ident]
        if cfg.get("modelo", "").startswith(ident + "/"):
            cfg["modelo"] = ""
        gravar(pasta_dados, cfg)
        if ident in segredos:
            segredos.pop(ident)
            gravar_segredos(pasta_dados, segredos)
        return {"ok": True, "provedores": publico(pasta_dados)["provedores"]}

    nome = str(corpo.get("nome") or "").strip()
    tipo = "anthropic" if corpo.get("tipo") == "anthropic" else "openai"
    url = str(corpo.get("url") or corpo.get("base_url") or "").strip().rstrip("/")
    modelos = _modelos(corpo.get("modelos"))
    if corpo.get("modelo") and not modelos:
        modelos = _modelos(corpo.get("modelo"))
    if not nome:
        raise ValueError("de um nome ao provedor")
    if tipo == "openai" and not url:
        raise ValueError("informe o endereco (URL) da API")
    if not url.startswith(("http://", "https://")):
        raise ValueError("a URL deve comecar com http:// ou https://")
    if not modelos:
        raise ValueError("informe ao menos um modelo")
    try:
        max_tokens = max(0, int(corpo.get("max_tokens") or 8192))
        contexto = max(1000, int(corpo.get("contexto") or 128000))
    except (TypeError, ValueError):
        raise ValueError("maximo de tokens e contexto precisam ser numeros")

    atual = next((p for p in lista if p["id"] == ident), None) if ident else None
    id_velho = ""
    if atual is None:
        novo_id = _id_livre(lista, id_de(nome))
        atual = {"id": novo_id}
        lista.append(atual)
    else:
        novo_id = _id_livre(lista, id_de(nome), ignorar=atual)
        if novo_id != atual["id"]:
            id_velho = atual["id"]
            atual["id"] = novo_id

    atual.update({
        "nome": nome, "tipo": tipo, "url": url, "modelos": modelos,
        "max_tokens": max_tokens, "contexto": contexto,
        "pensamento": bool(corpo.get("pensamento", True)),
        "formato_pensamento": formato_pensamento(corpo.get("formato_pensamento")),
        "temperatura": temperatura_valida(corpo.get("temperatura")),
        "stream": tri_estado(corpo.get("stream")),
    })

    nova_chave = str(corpo.get("chave") or "").strip()
    if nova_chave:
        segredos[atual["id"]] = nova_chave
        gravar_segredos(pasta_dados, segredos)
    if id_velho and nova_chave == "" and id_velho in segredos:
        segredos[atual["id"]] = segredos.pop(id_velho)
        gravar_segredos(pasta_dados, segredos)

    if id_velho and cfg.get("modelo", "").startswith(id_velho + "/"):
        cfg["modelo"] = _mover_modelo(cfg["modelo"], id_velho, atual["id"])
    if not cfg.get("modelo") and modelos:
        cfg["modelo"] = atual["id"] + "/" + modelos[0]
    gravar(pasta_dados, cfg)
    return {"ok": True, "provedores": publico(pasta_dados)["provedores"]}


def remover_provedor(pasta_dados, ident):
    return salvar_provedor(pasta_dados, {"acao": "remover", "id": ident})


def definir_modelo(pasta_dados, canonico):
    """Troca o modelo em uso, validando que ele existe."""
    alvo = str(canonico or "").strip()
    if not alvo:
        raise ValueError("informe o modelo")
    resolver_modelo(pasta_dados, alvo)
    cfg = ler(pasta_dados)
    cfg["modelo"] = alvo
    gravar(pasta_dados, cfg)
    return alvo
```


## `atenaspy/nucleo/projetos.py`

```python
"""Projetos do agente.

Não há cópia nem atalho: o projeto `raiz` é o próprio app — o mesmo
`atenaspy/`, `www/`, `tests/` que o servidor executa. As demais opções são as
subpastas de `workspace/`, criadas pelo usuário.
"""

import os

from atenaspy.nucleo import caminhos

IGNORAR = {"__pycache__", ".git"}
NOME_RAIZ = "raiz"


def limpar_atalhos_antigos():
    """Remove workspace/Atenas se ele só contiver atalhos (formato abandonado)."""
    pasta = os.path.join(caminhos.workspace(), "Atenas")
    if not os.path.isdir(pasta) or os.path.islink(pasta):
        return False
    itens = os.listdir(pasta)
    if itens and not all(os.path.islink(os.path.join(pasta, item)) for item in itens):
        return False
    for item in itens:
        try:
            os.unlink(os.path.join(pasta, item))
        except OSError:
            return False
    try:
        os.rmdir(pasta)
    except OSError:
        return False
    return True


def listar():
    """`raiz` (o app inteiro) + subpastas de workspace/."""
    itens = [NOME_RAIZ]
    base = caminhos.workspace()
    if os.path.isdir(base):
        itens += sorted(
            nome for nome in os.listdir(base)
            if os.path.isdir(os.path.join(base, nome)) and nome not in IGNORAR
        )
    return itens


def existe(nome):
    return str(nome) in listar()
```


## `atenaspy/nucleo/provedor.py`

```python
"""Descobrir os modelos de um provedor (GET {url}/models, tipo OpenAI)."""

import json
import urllib.error
import urllib.request

from atenaspy.nucleo import config, tls

PRAZO = 15


def _requisitar(url, chave, caminho="/models", prazo=PRAZO):
    pedido = urllib.request.Request(
        url.rstrip("/") + caminho,
        headers={
            "Authorization": "Bearer " + chave,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(pedido, timeout=prazo, context=tls.contexto()) as resposta:
        bruto = resposta.read()
        return json.loads(bruto.decode("utf-8", "replace") or "{}")


def modelos(pasta_dados, ident):
    """Devolve (ok, lista_de_ids, mensagem). Não altera o cartão."""
    provedor = config.achar(pasta_dados, ident)
    if provedor is None:
        return False, [], "provedor nao encontrado: " + str(ident)
    if provedor.get("tipo") == "anthropic":
        return False, [], ("a API da Anthropic nao lista modelos: "
                           "cadastre os modelos no cartao")
    chave = config.chave(pasta_dados, ident)
    if not chave:
        return False, [], "provedor sem chave cadastrada"
    try:
        dados = _requisitar(provedor["url"], chave)
    except urllib.error.HTTPError as erro:
        detalhe = erro.read().decode("utf-8", "replace")[:300]
        if erro.code in (401, 403):
            return False, [], "chave recusada (HTTP %d): %s" % (erro.code, detalhe)
        return False, [], "HTTP %d: %s" % (erro.code, detalhe)
    except urllib.error.URLError as erro:
        return False, [], "nao consegui conectar: %s" % erro.reason
    except (TimeoutError, OSError) as erro:
        return False, [], "falha de rede: %s" % erro
    except ValueError:
        return False, [], "a resposta nao e JSON valido"
    itens = dados.get("data") if isinstance(dados, dict) else None
    if not isinstance(itens, list):
        return False, [], "resposta sem campo 'data' (nao parece /models)"
    ids = [i.get("id") for i in itens if isinstance(i, dict) and i.get("id")]
    return True, sorted(ids), ""


def testar(pasta_dados, ident, modelo=""):
    """Testa o provedor de verdade e devolve o que falhou, etapa por etapa.

    Etapa 1: GET /models (valida URL e chave).
    Etapa 2: POST /chat/completions com "ping" e 1 token (valida o modelo).
    """
    from atenaspy.nucleo import stream

    provedor = config.achar(pasta_dados, ident)
    if provedor is None:
        raise ValueError("provedor nao encontrado: " + str(ident))
    if not config.chave(pasta_dados, ident):
        raise ValueError("provedor sem chave cadastrada")

    etapas = []
    ok_models, lista, mensagem = modelos(pasta_dados, ident)
    etapas.append({
        "etapa": "GET /models",
        "ok": ok_models,
        "detalhe": mensagem if not ok_models else "%d modelos" % len(lista),
    })

    nome_modelo = str(modelo or "").strip()
    if "/" in nome_modelo:
        nome_modelo = nome_modelo.split("/", 1)[1]
    if not nome_modelo:
        nome_modelo = (provedor.get("modelos") or [""])[0]
    if not nome_modelo:
        etapas.append({"etapa": "POST /chat/completions", "ok": False,
                       "detalhe": "nenhum modelo cadastrado no cartao"})
        return {"ok": False, "etapas": etapas,
                "sugestao": "cadastre ao menos um modelo e salve"}

    alvo = {"provedor": provedor, "modelo": nome_modelo,
            "chave": config.chave(pasta_dados, ident),
            "canonico": ident + "/" + nome_modelo}
    try:
        eventos = list(stream.conversar(
            alvo, [{"role": "user", "content": "ping"}], None, prazo=30))
        final = eventos[-1]
        texto = (final["mensagem"].get("content") or "").strip()
        etapas.append({
            "etapa": "POST /chat/completions",
            "ok": True,
            "detalhe": ("resposta: " + texto[:80]) if texto else "respondeu sem texto",
        })
    except Exception as erro:  # a mensagem é o diagnóstico que faltava
        etapas.append({"etapa": "POST /chat/completions", "ok": False,
                       "detalhe": str(erro)})

    falhou = [e for e in etapas if not e["ok"]]
    sugestao = ""
    if falhou:
        detalhe = " ".join(e["detalhe"] for e in falhou)
        if "401" in detalhe or "403" in detalhe or "chave recusada" in detalhe.lower():
            sugestao = "a chave foi recusada: confira se ela e do provedor certo e se tem saldo"
        elif "404" in detalhe:
            sugestao = "endereco ou modelo inexistente: confira a URL base (termina em /v1?) e o nome do modelo"
        elif "certificate" in detalhe.lower() or "certifi" in detalhe.lower():
            sugestao = "falha de certificado TLS: instale esta versao que usa os CA do Android"
        elif "429" in detalhe:
            sugestao = "limite de uso do provedor: espere um pouco"
        elif "model" in detalhe.lower():
            sugestao = "o modelo nao foi aceito: use Descobrir modelos e escolha um da lista"
        else:
            sugestao = "veja o detalhe acima e o log no Backend"
    return {"ok": not falhou, "etapas": etapas, "sugestao": sugestao,
            "modelo": nome_modelo}
```


## `atenaspy/nucleo/runtime.py`

```python
"""Execução de comandos e de código Python.

Shell: subprocesso de `/system/bin/sh` (ou `/bin/sh` no Termux/desktop).

Python: o APK não tem binário `python` — o interpretador é uma biblioteca
embutida. Por isso o código roda num processo filho criado com `os.fork()`,
que já nasce com o interpretador carregado. O pai lê a saída por um pipe e
mata o filho com SIGKILL quando o prazo estoura: timeout de verdade, não
cooperativo.
"""

import os
import resource
import select
import signal
import subprocess
import sys
import time
import traceback

LIMITE_SAIDA = 64 * 1024
PRAZO_PADRAO = 10
PRAZO_MAXIMO = 120
SHELLS = ("/system/bin/sh", "/bin/sh")


def prazo_valido(prazo):
    try:
        valor = int(prazo)
    except (TypeError, ValueError):
        return PRAZO_PADRAO
    return max(1, min(PRAZO_MAXIMO, valor))


def _texto(bruto):
    if not bruto:
        return ""
    if isinstance(bruto, str):
        return bruto
    return bruto.decode("utf-8", "replace")


def _limitar(texto):
    if len(texto) <= LIMITE_SAIDA:
        return texto
    return texto[:LIMITE_SAIDA] + "\n[... saida truncada em %d bytes]" % LIMITE_SAIDA


def _shell():
    for candidato in SHELLS:
        if os.path.exists(candidato):
            return candidato
    raise RuntimeError("nenhum shell encontrado")


def executar_shell(comando, prazo=PRAZO_PADRAO, cwd=None):
    """Roda um comando shell e devolve {codigo, saida, estourou, segundos}."""
    if not str(comando or "").strip():
        raise ValueError("comando vazio")
    limite = prazo_valido(prazo)
    inicio = time.time()
    try:
        pronto = subprocess.run(
            [_shell(), "-c", str(comando)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=limite,
            cwd=cwd or os.getcwd(),
        )
    except subprocess.TimeoutExpired as erro:
        return {
            "codigo": 124,
            "saida": _limitar(_texto(erro.stdout)),
            "estourou": True,
            "segundos": round(time.time() - inicio, 2),
        }
    return {
        "codigo": pronto.returncode,
        "saida": _limitar(_texto(pronto.stdout)),
        "estourou": False,
        "segundos": round(time.time() - inicio, 2),
    }


def _filho(escrita, codigo, prazo):
    """Corpo do processo filho: nunca retorna."""
    falhou = False
    try:
        # Descarta o buffer herdado do stdout do pai: sem isto, o filho
        # escreve no pipe tudo o que o processo pai tinha pendente.
        vazio = os.open(os.devnull, os.O_RDWR)
        os.dup2(vazio, 0)  # sem stdin: codigo do usuario nao le o terminal
        os.dup2(vazio, 1)
        os.dup2(vazio, 2)
        try:
            sys.stdout.flush()
            sys.stderr.flush()
        except (ValueError, OSError):
            pass
        os.close(vazio)

        os.dup2(escrita, 1)
        os.dup2(escrita, 2)
        if escrita > 2:
            os.close(escrita)

        try:
            resource.setrlimit(resource.RLIMIT_CPU, (prazo, prazo + 1))
        except (ValueError, OSError):
            pass

        try:
            exec(compile(codigo, "<atenas>", "exec"), {"__name__": "__atenas__"})
        except SystemExit as saida:
            falhou = bool(getattr(saida, "code", 0))
        except BaseException:
            traceback.print_exc()
            falhou = True

        try:
            sys.stdout.flush()
            sys.stderr.flush()
        except (ValueError, OSError):
            pass
    except BaseException:
        falhou = True
    finally:
        os._exit(1 if falhou else 0)


def _matar(pid):
    try:
        os.kill(pid, signal.SIGKILL)
    except OSError:
        pass


def _codigo_de(status):
    if os.WIFEXITED(status):
        return os.WEXITSTATUS(status)
    if os.WIFSIGNALED(status):
        return -os.WTERMSIG(status)
    return -1


def _esperar(pid, paciencia=2.0):
    fim = time.time() + paciencia
    while time.time() < fim:
        try:
            colhido, status = os.waitpid(pid, os.WNOHANG)
        except ChildProcessError:
            return 0
        if colhido:
            return _codigo_de(status)
        time.sleep(0.02)
    _matar(pid)
    try:
        _, status = os.waitpid(pid, 0)
    except ChildProcessError:
        return -1
    return _codigo_de(status)


def _drenar(descritor, pid, limite):
    """Lê o pipe até EOF ou até o prazo. Devolve (texto, estourou, total)."""
    pedacos = []
    total = 0
    estourou = False
    fim = time.time() + limite
    try:
        while True:
            restante = fim - time.time()
            if restante <= 0:
                estourou = True
                _matar(pid)
                break
            pronto, _, _ = select.select([descritor], [], [], restante)
            if not pronto:
                estourou = True
                _matar(pid)
                break
            pedaco = os.read(descritor, 8192)
            if not pedaco:
                break
            if total < LIMITE_SAIDA:
                pedacos.append(pedaco[: LIMITE_SAIDA - total])
            total += len(pedaco)
    finally:
        os.close(descritor)
    return _texto(b"".join(pedacos)), estourou, total


def executar_python(codigo, prazo=PRAZO_PADRAO):
    """Roda Python num processo filho e devolve {codigo, saida, estourou, segundos}."""
    if not hasattr(os, "fork"):
        raise RuntimeError("esta plataforma nao tem os.fork()")
    texto = str(codigo or "")
    if not texto.strip():
        raise ValueError("codigo vazio")
    limite = prazo_valido(prazo)
    inicio = time.time()
    leitura, escrita = os.pipe()
    try:
        pid = os.fork()
    except OSError:
        os.close(leitura)
        os.close(escrita)
        raise
    if pid == 0:
        try:
            os.close(leitura)
        except OSError:
            pass
        _filho(escrita, texto, limite)
    os.close(escrita)
    saida, estourou, total = _drenar(leitura, pid, limite)
    codigo_fim = _esperar(pid)
    if total > LIMITE_SAIDA:
        saida += "\n[... saida truncada em %d bytes]" % LIMITE_SAIDA
    return {
        "codigo": codigo_fim,
        "saida": saida,
        "estourou": estourou,
        "segundos": round(time.time() - inicio, 2),
    }
```


## `atenaspy/nucleo/seguranca.py`

```python
"""Token de acesso ao servidor local.

`127.0.0.1` no Android é alcançável por qualquer app do aparelho (o namespace
de rede é compartilhado), então toda rota exige token. Ele nasce aleatório no
primeiro boot e fica em dados/token, com permissão 600.
"""

import os
import secrets

TAMANHO_TOKEN = 24


def ler_ou_criar_token(caminho):
    """Devolve o token existente ou cria um novo (permissão 600)."""
    try:
        with open(caminho, encoding="utf-8") as f:
            existente = f.read().strip()
        if existente:
            return existente
    except OSError:
        pass
    token = secrets.token_urlsafe(TAMANHO_TOKEN)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    fd = os.open(caminho, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(token)
    try:
        os.chmod(caminho, 0o600)
    except OSError:
        pass
    return token


def token_confere(recebido, esperado):
    """Comparação em tempo constante; token vazio nunca confere."""
    if not recebido or not esperado:
        return False
    return secrets.compare_digest(str(recebido), str(esperado))
```


## `atenaspy/nucleo/sessoes.py`

```python
"""Sessões de conversa, no mesmo espírito do UruChat.

dados/sessoes/<id>/meta.json      id, titulo, criada, atualizada, provedor, modelo
dados/sessoes/<id>/mensagens.jsonl uma mensagem JSON por linha

O id é `s_<milissegundos>` e é validado antes de virar caminho, para que a
interface não consiga apontar para fora de dados/sessoes.
"""

import json
import os
import re
import shutil
import time

PADRAO_ID = re.compile(r"^s_[0-9]{10,20}$")
TITULO_MAX = 60


def _raiz(pasta_dados):
    return os.path.join(pasta_dados, "sessoes")


def _pasta(pasta_dados, ident):
    if not PADRAO_ID.match(str(ident or "")):
        raise ValueError("id de sessao invalido: " + str(ident))
    return os.path.join(_raiz(pasta_dados), ident)


def _ler_json(caminho, padrao):
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        return dados if isinstance(dados, dict) else dict(padrao)
    except (OSError, ValueError):
        return dict(padrao)


def _gravar_json(caminho, dados):
    temporario = caminho + ".tmp"
    with open(temporario, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=2)
    os.replace(temporario, caminho)


def novo_id():
    return "s_%d" % int(time.time() * 1000)


def criar(pasta_dados, titulo=""):
    raiz = _raiz(pasta_dados)
    os.makedirs(raiz, exist_ok=True)
    ident = novo_id()
    while os.path.isdir(os.path.join(raiz, ident)):
        time.sleep(0.002)
        ident = novo_id()
    os.makedirs(os.path.join(raiz, ident))
    agora = time.time()
    meta = {
        "id": ident,
        "titulo": (titulo or "nova conversa").strip()[:TITULO_MAX],
        "criada": agora,
        "atualizada": agora,
        "provedor": "",
        "modelo": "",
    }
    _gravar_json(os.path.join(raiz, ident, "meta.json"), meta)
    return meta


def listar(pasta_dados):
    raiz = _raiz(pasta_dados)
    if not os.path.isdir(raiz):
        return []
    itens = []
    for nome in os.listdir(raiz):
        if not PADRAO_ID.match(nome):
            continue
        meta = _ler_json(os.path.join(raiz, nome, "meta.json"), {"id": nome})
        meta.setdefault("id", nome)
        itens.append({
            "id": meta["id"],
            "titulo": meta.get("titulo", ""),
            "atualizada": meta.get("atualizada", 0),
            "provedor": meta.get("provedor", ""),
            "modelo": meta.get("modelo", ""),
        })
    itens.sort(key=lambda item: item["atualizada"] or 0, reverse=True)
    return itens


def meta(pasta_dados, ident):
    caminho = os.path.join(_pasta(pasta_dados, ident), "meta.json")
    if not os.path.isfile(caminho):
        raise FileNotFoundError("sessao nao encontrada: " + str(ident))
    return _ler_json(caminho, {"id": ident})


def atualizar_meta(pasta_dados, ident, **campos):
    caminho = os.path.join(_pasta(pasta_dados, ident), "meta.json")
    dados = meta(pasta_dados, ident)
    for chave, valor in campos.items():
        dados[chave] = valor
    dados["atualizada"] = time.time()
    _gravar_json(caminho, dados)
    return dados


def ler(pasta_dados, ident):
    pasta = _pasta(pasta_dados, ident)
    dados = meta(pasta_dados, ident)
    mensagens = []
    caminho = os.path.join(pasta, "mensagens.jsonl")
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            for linha in arquivo:
                linha = linha.strip()
                if not linha:
                    continue
                try:
                    mensagens.append(json.loads(linha))
                except ValueError:
                    continue
    except OSError:
        pass
    return {"meta": dados, "mensagens": mensagens}


def anexar(pasta_dados, ident, mensagem):
    if not isinstance(mensagem, dict) or not mensagem.get("role"):
        raise ValueError("mensagem precisa de 'role'")
    pasta = _pasta(pasta_dados, ident)
    dados = meta(pasta_dados, ident)
    with open(os.path.join(pasta, "mensagens.jsonl"), "a", encoding="utf-8") as arquivo:
        arquivo.write(json.dumps(mensagem, ensure_ascii=False) + "\n")
    campos = {"atualizada": time.time()}
    if dados.get("titulo") in ("", "nova conversa") and mensagem.get("role") == "user":
        texto = str(mensagem.get("content") or "").strip().replace("\n", " ")
        if texto:
            campos["titulo"] = texto[:TITULO_MAX]
    return atualizar_meta(pasta_dados, ident, **campos)


def limpar(pasta_dados, ident):
    pasta = _pasta(pasta_dados, ident)
    mensagens = os.path.join(pasta, "mensagens.jsonl")
    if os.path.isfile(mensagens):
        os.remove(mensagens)
    return atualizar_meta(pasta_dados, ident, titulo="nova conversa")


def renomear(pasta_dados, ident, titulo):
    limpo = str(titulo or "").strip()[:TITULO_MAX]
    if not limpo:
        raise ValueError("titulo vazio")
    return atualizar_meta(pasta_dados, ident, titulo=limpo)


def apagar(pasta_dados, ident):
    pasta = _pasta(pasta_dados, ident)
    if not os.path.isdir(pasta):
        raise FileNotFoundError("sessao nao encontrada: " + str(ident))
    shutil.rmtree(pasta)
    return {"apagada": ident}
```


## `atenaspy/nucleo/stream.py`

```python
"""Streaming da API do provedor (SSE), no formato do UruChat.

O texto chega picotado; as tool_calls também, identificadas por `index` e
remontadas aqui. O consumidor recebe eventos:
    {"tipo": "delta", "texto": ...}
    {"tipo": "fim", "mensagem": {...}, "uso": {...}}
"""

import json
import urllib.error
import urllib.request

from atenaspy.nucleo import tls

PRAZO = 180


def _erro_http(erro):
    detalhe = ""
    try:
        detalhe = erro.read().decode("utf-8", "replace")[:300]
    except Exception:
        pass
    if erro.code in (401, 403):
        return "chave recusada (HTTP %d): %s" % (erro.code, detalhe)
    if erro.code == 429:
        return "limite de uso do provedor (HTTP 429): %s" % detalhe
    return "HTTP %d: %s" % (erro.code, detalhe)


def _corpo(alvo, mensagens, ferramentas):
    """Corpo da requisição, com os campos do cartão do provedor."""
    provedor = alvo["provedor"]
    corpo = {
        "model": alvo["modelo"],
        "messages": mensagens,
        "stream": True if provedor.get("stream") is not False else False,
        "max_tokens": provedor.get("max_tokens") or 8192,
    }
    if not corpo["stream"]:
        corpo.pop("stream")
    temperatura = provedor.get("temperatura")
    if temperatura is not None:
        corpo["temperature"] = temperatura
    if provedor.get("pensamento") and provedor.get("formato_pensamento") == "deepseek":
        corpo["thinking"] = {"type": "enabled"}
    if provedor.get("pensamento") and provedor.get("formato_pensamento") == "openrouter":
        corpo["reasoning"] = {"enabled": True}
    if ferramentas:
        corpo["tools"] = ferramentas
        corpo["tool_choice"] = "auto"
    return corpo


def conversar(alvo, mensagens, ferramentas=None, prazo=PRAZO):
    """Gerador de eventos. `alvo` vem de config.resolver_modelo()."""
    provedor = alvo["provedor"]
    if provedor.get("tipo") == "anthropic":
        raise ValueError("conversa com a Anthropic ainda nao implementada neste app")
    corpo = _corpo(alvo, mensagens, ferramentas)
    pedido = urllib.request.Request(
        provedor["url"].rstrip("/") + "/chat/completions",
        data=json.dumps(corpo).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + alvo["chave"],
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        },
    )
    try:
        resposta = urllib.request.urlopen(pedido, timeout=prazo, context=tls.contexto())
    except urllib.error.HTTPError as erro:
        raise ValueError(_erro_http(erro))
    except urllib.error.URLError as erro:
        raise ValueError("nao consegui conectar: %s" % erro.reason)

    conteudo = ""
    uso = {}
    chamadas = {}
    motivo = ""
    sem_stream = not corpo.get("stream")
    with resposta:
        if sem_stream:
            bruto = json.loads(resposta.read().decode("utf-8", "replace") or "{}")
            escolha = (bruto.get("choices") or [{}])[0] or {}
            mensagem = escolha.get("message") or {}
            conteudo = mensagem.get("content") or ""
            if conteudo:
                yield {"tipo": "delta", "texto": conteudo}
            if mensagem.get("tool_calls"):
                chamadas = {i: c for i, c in enumerate(mensagem["tool_calls"])}
            motivo = escolha.get("finish_reason") or ""
            uso = bruto.get("usage") or {}
        else:
            for cru in resposta:
                linha = cru.decode("utf-8", "replace").strip()
                if not linha.startswith("data:"):
                    continue
                carga = linha[5:].strip()
                if carga == "[DONE]":
                    break
                try:
                    evento = json.loads(carga)
                except ValueError:
                    continue
                if evento.get("usage"):
                    uso = evento["usage"]
                escolhas = evento.get("choices") or []
                if not escolhas:
                    continue
                escolha = escolhas[0] or {}
                delta = escolha.get("delta") or {}
                motivo = escolha.get("finish_reason") or motivo
                pedaco = delta.get("content") or ""
                if pedaco:
                    conteudo += pedaco
                    yield {"tipo": "delta", "texto": pedaco}
                for chamada in delta.get("tool_calls") or []:
                    indice = int(chamada.get("index") or 0)
                    alvo_chamada = chamadas.setdefault(
                        indice, {"id": "", "type": "function",
                                 "function": {"name": "", "arguments": ""}})
                    if chamada.get("id"):
                        alvo_chamada["id"] = chamada["id"]
                    funcao = chamada.get("function") or {}
                    if funcao.get("name"):
                        alvo_chamada["function"]["name"] += funcao["name"]
                    if funcao.get("arguments"):
                        alvo_chamada["function"]["arguments"] += funcao["arguments"]

    mensagem = {"role": "assistant", "content": conteudo}
    if chamadas:
        mensagem["tool_calls"] = [chamadas[i] for i in sorted(chamadas)]
    yield {"tipo": "fim", "mensagem": mensagem, "uso": uso, "motivo": motivo}
```


## `atenaspy/nucleo/tls.py`

```python
"""Contexto TLS com certificados que existem de fato no Android.

O Python embutido no APK não traz CA bundle. Além disso, apontar `capath`
para `/system/etc/security/cacerts` **não funciona**: o contexto é criado com
zero raízes (o OpenSSL do p4a não monta o hash por lá). O caminho que funciona
é concatenar os PEMs do Android num arquivo único e usá-lo como `cafile`.

Ordem: certifi → PEMs do Android concatenados (cache em dados/ca-android.pem)
→ capath → padrão. Todo candidato só é aceito se tiver raízes de verdade.
"""

import os
import ssl

CACERTS_ANDROID = "/system/etc/security/cacerts"
NOME_CACHE = "ca-android.pem"


def _raizes(contexto):
    try:
        return len(contexto.get_ca_certs() or [])
    except (ssl.SSLError, ValueError):
        return 0


def ca_android(pasta_dados=None):
    """Concatena os PEMs do Android em dados/ca-android.pem e devolve o caminho."""
    if not os.path.isdir(CACERTS_ANDROID):
        return None
    try:
        from atenaspy.nucleo import caminhos

        pasta = pasta_dados or caminhos.dados()
        os.makedirs(pasta, exist_ok=True)
        destino = os.path.join(pasta, NOME_CACHE)
        if os.path.isfile(destino) and os.path.getsize(destino) > 0:
            return destino
        pedacos = []
        for nome in sorted(os.listdir(CACERTS_ANDROID)):
            try:
                with open(os.path.join(CACERTS_ANDROID, nome), "rb") as arquivo:
                    dados = arquivo.read()
            except OSError:
                continue
            if b"BEGIN CERTIFICATE" in dados:
                pedacos.append(dados)
        if not pedacos:
            return None
        temporario = destino + ".tmp"
        with open(temporario, "wb") as arquivo:
            arquivo.write(b"\n".join(pedacos))
        os.replace(temporario, destino)
        return destino
    except (OSError, ImportError):
        return None


def contexto(pasta_dados=None):
    """SSLContext com raízes válidas; nunca devolve contexto vazio em silêncio."""
    try:
        import certifi

        candidato = ssl.create_default_context(cafile=certifi.where())
        if _raizes(candidato):
            return candidato
    except (ImportError, OSError, ssl.SSLError):
        pass

    caminho = ca_android(pasta_dados)
    if caminho:
        try:
            candidato = ssl.create_default_context(cafile=caminho)
            if _raizes(candidato):
                return candidato
        except (OSError, ssl.SSLError):
            pass

    if os.path.isdir(CACERTS_ANDROID):
        try:
            candidato = ssl.create_default_context(capath=CACERTS_ANDROID)
            if _raizes(candidato):
                return candidato
        except (OSError, ssl.SSLError):
            pass

    padrao = ssl.create_default_context()
    if _raizes(padrao):
        return padrao
    raise ValueError("nenhuma autoridade certificadora encontrada no aparelho")


def configurar_ambiente(pasta_dados=None):
    """Aponta SSL_CERT_FILE/SSL_CERT_DIR para uma fonte com raízes."""
    try:
        import certifi

        os.environ.setdefault("SSL_CERT_FILE", certifi.where())
        return "certifi"
    except (ImportError, OSError):
        pass
    caminho = ca_android(pasta_dados)
    if caminho:
        os.environ.setdefault("SSL_CERT_FILE", caminho)
        return caminho
    if os.path.isdir(CACERTS_ANDROID):
        os.environ.setdefault("SSL_CERT_DIR", CACERTS_ANDROID)
        return CACERTS_ANDROID
    return "padrao"


def diagnostico(pasta_dados=None):
    """Fonte usada e quantas raízes — aparece em /api/sistema."""
    try:
        ctx = contexto(pasta_dados)
        return {"fonte": configurar_ambiente(pasta_dados), "raizes": _raizes(ctx)}
    except ValueError as erro:
        return {"fonte": "nenhuma", "raizes": 0, "erro": str(erro)}
```


---

# 3. Rotas HTTP

## `atenaspy/rotas/__init__.py`

```python
"""Rotas HTTP do Atenas: uma responsabilidade por módulo."""
```


## `atenaspy/rotas/agentes.py`

```python
"""Agentes e projetos: listar, criar/editar, apagar e os projetos do Workspace."""

from atenaspy.nucleo import agentes, caminhos, projetos


def listar(consulta):
    return {"agentes": agentes.listar(caminhos.dados())}


def salvar(consulta, corpo):
    return {"ok": True, "agente": agentes.salvar(caminhos.dados(), corpo)}


def apagar(consulta, corpo):
    return agentes.apagar(caminhos.dados(), corpo.get("id"))


def listar_projetos(consulta):
    return {"projetos": projetos.listar()}
```


## `atenaspy/rotas/arquivos.py`

```python
"""Arquivos do app: listar, ler, gravar, criar pasta, renomear, apagar,
baixar e enviar.

Caminhos são sempre relativos à raiz do app e passam por `caminhos.resolver`,
que recusa sair da raiz. Toda gravação faz cópia de segurança antes.
"""

import base64
import mimetypes
import os

from atenaspy.nucleo import backup, caminhos

LIMITE_LEITURA = 512 * 1024
LIMITE_GRAVACAO = 1024 * 1024
LIMITE_ENVIO = 8 * 1024 * 1024
# Nada é escondido: a árvore do app é a árvore real. Só o temporário de
# gravação (usado por milissegundos) não aparece.
OCULTAR = {".atenas-tmp"}
TIPOS = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".webmanifest": "application/manifest+json",
}


def _texto(consulta, chave):
    valores = consulta.get(chave) or [""]
    return valores[0] if isinstance(valores, list) else str(valores)


def _brigadeiro(corpo, chave, obrigatorio=True):
    valor = corpo.get(chave)
    if valor is None or str(valor).strip() == "":
        if obrigatorio:
            raise ValueError("campo '%s' obrigatorio" % chave)
        return ""
    return str(valor)


def listar(consulta):
    pedido = _texto(consulta, "dir")
    pasta = caminhos.resolver(pedido) if pedido else caminhos.raiz()
    if not os.path.isdir(pasta):
        raise FileNotFoundError("nao e uma pasta: " + pedido)
    itens = []
    for nome in sorted(os.listdir(pasta), key=str.lower):
        if nome in OCULTAR or nome.endswith(".atenas-tmp"):
            continue
        caminho = os.path.join(pasta, nome)
        eh_pasta = os.path.isdir(caminho)
        itens.append({
            "nome": nome,
            "caminho": caminhos.relativo(caminho),
            "pasta": eh_pasta,
            "tamanho": 0 if eh_pasta else os.path.getsize(caminho),
        })
    return {"dir": caminhos.relativo(pasta), "itens": itens}


def ler(consulta):
    pedido = _texto(consulta, "caminho")
    alvo = caminhos.resolver(pedido)
    if os.path.isdir(alvo):
        raise IsADirectoryError("e uma pasta: " + pedido)
    tamanho = os.path.getsize(alvo)
    if tamanho > LIMITE_LEITURA:
        raise ValueError("arquivo grande demais para editar (%d bytes)" % tamanho)
    with open(alvo, "rb") as arquivo:
        bruto = arquivo.read()
    try:
        texto = bruto.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("arquivo binario: " + pedido)
    dados = {"caminho": caminhos.relativo(alvo), "conteudo": texto, "tamanho": tamanho}
    copias = backup.listar(caminhos.relativo(alvo), caminhos.backups())
    if copias:
        dados["backups"] = copias
    return dados


def validar_python(alvo, bruto):
    """Recusa gravar .py que nao compila: um erro de sintaxe pode brickar o app."""
    if not str(alvo).lower().endswith(".py"):
        return
    try:
        texto = bruto.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("arquivo .py precisa ser UTF-8")
    try:
        compile(texto, os.path.basename(alvo), "exec")
    except SyntaxError as erro:
        raise ValueError(
            "erro de sintaxe em %s (linha %s): %s"
            % (os.path.basename(alvo), erro.lineno, erro.msg))


def _gravar_bytes(alvo, bruto):
    os.makedirs(os.path.dirname(alvo), exist_ok=True)
    temporario = alvo + ".atenas-tmp"
    descritor = os.open(temporario, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descritor, "wb") as arquivo:
        arquivo.write(bruto)
    os.replace(temporario, alvo)


def gravar(consulta, corpo):
    pedido = _brigadeiro(corpo, "caminho")
    conteudo = corpo.get("conteudo")
    if not isinstance(conteudo, str):
        raise ValueError("campo 'conteudo' deve ser texto")
    bruto = conteudo.encode("utf-8")
    if len(bruto) > LIMITE_GRAVACAO:
        raise ValueError("conteudo grande demais (%d bytes)" % len(bruto))
    alvo = caminhos.resolver(pedido)
    if os.path.isdir(alvo):
        raise IsADirectoryError("e uma pasta: " + pedido)
    validar_python(alvo, bruto)
    backup.guardar(alvo, caminhos.raiz(), caminhos.backups())
    _gravar_bytes(alvo, bruto)
    return {"caminho": caminhos.relativo(alvo), "tamanho": len(bruto)}


def criar_pasta(consulta, corpo):
    pedido = _brigadeiro(corpo, "caminho")
    alvo = caminhos.resolver(pedido)
    if os.path.isfile(alvo):
        raise ValueError("ja existe um arquivo com esse nome: " + pedido)
    os.makedirs(alvo, exist_ok=True)
    return {"caminho": caminhos.relativo(alvo)}


def renomear(consulta, corpo):
    origem = caminhos.resolver(_brigadeiro(corpo, "de"))
    destino = caminhos.resolver(_brigadeiro(corpo, "para"))
    if origem == caminhos.raiz():
        raise ValueError("a raiz do app nao pode ser renomeada")
    if not os.path.exists(origem):
        raise FileNotFoundError("nao existe: " + str(corpo.get("de")))
    if os.path.exists(destino):
        raise ValueError("destino ja existe: " + str(corpo.get("para")))
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    os.rename(origem, destino)
    return {"de": caminhos.relativo(origem), "para": caminhos.relativo(destino)}


def apagar(consulta, corpo):
    pedido = _brigadeiro(corpo, "caminho")
    alvo = caminhos.resolver(pedido)
    if alvo == caminhos.raiz():
        raise ValueError("a raiz do app nao pode ser apagada")
    if os.path.isdir(alvo):
        if not corpo.get("recursivo"):
            raise ValueError("e uma pasta: envie 'recursivo': true para apagar")
        for raiz, pastas, nomes in os.walk(alvo, topdown=False):
            for nome in nomes:
                os.remove(os.path.join(raiz, nome))
            for nome in pastas:
                os.rmdir(os.path.join(raiz, nome))
        os.rmdir(alvo)
    elif os.path.isfile(alvo):
        os.remove(alvo)
    else:
        raise FileNotFoundError("nao existe: " + pedido)
    return {"apagado": caminhos.relativo(alvo)}


def baixar(consulta):
    """Devolve (codigo, bytes, tipo) — não é JSON."""
    pedido = _texto(consulta, "caminho")
    alvo = caminhos.resolver(pedido)
    if not os.path.isfile(alvo):
        raise FileNotFoundError("nao existe: " + pedido)
    extensao = os.path.splitext(alvo)[1].lower()
    tipo = TIPOS.get(extensao) or mimetypes.guess_type(alvo)[0] or "application/octet-stream"
    with open(alvo, "rb") as arquivo:
        return 200, arquivo.read(), tipo


def enviar(consulta, corpo):
    pedido = _brigadeiro(corpo, "caminho")
    dados = _brigadeiro(corpo, "conteudo_base64")
    try:
        bruto = base64.b64decode(dados, validate=True)
    except (ValueError, base64.binascii.Error):
        raise ValueError("conteudo_base64 invalido")
    if len(bruto) > LIMITE_ENVIO:
        raise ValueError("arquivo grande demais (%d bytes)" % len(bruto))
    alvo = caminhos.resolver(pedido)
    if os.path.isdir(alvo):
        raise IsADirectoryError("e uma pasta: " + pedido)
    validar_python(alvo, bruto)
    backup.guardar(alvo, caminhos.raiz(), caminhos.backups())
    _gravar_bytes(alvo, bruto)
    return {"caminho": caminhos.relativo(alvo), "tamanho": len(bruto)}


def backups(consulta):
    pedido = _texto(consulta, "caminho")
    alvo = caminhos.resolver(pedido)
    relativo = caminhos.relativo(alvo)
    return {"caminho": relativo, "copias": backup.listar(relativo, caminhos.backups())}


def restaurar(consulta, corpo):
    pedido = _brigadeiro(corpo, "caminho")
    nome = _brigadeiro(corpo, "copia")
    alvo = caminhos.resolver(pedido)
    backup.restaurar(caminhos.relativo(alvo), nome, alvo, caminhos.backups())
    return {"caminho": caminhos.relativo(alvo), "copia": nome, "tamanho": os.path.getsize(alvo)}
```


## `atenaspy/rotas/chat.py`

```python
"""Chat do agente com streaming próprio (SSE) e sessões persistentes.

O corpo do pedido é JSON: {"mensagem": "...", "sessao": "s_...", "provedor": "..."}.
A resposta é `text/event-stream`, um JSON por evento:
    {"tipo": "sessao", "id"}      primeira linha, sempre
    {"tipo": "delta", "texto"}    pedaço de resposta
    {"tipo": "chamada", "nome", "argumentos"}   ferramenta pedida
    {"tipo": "resultado", "nome", "resultado"}  retorno da ferramenta
    {"tipo": "fim", "uso"} | {"tipo": "erro", "mensagem"}
"""

import json
import logging

from atenaspy.nucleo import agente, caminhos, sessoes


def sessao_padrao(pasta_dados):
    itens = sessoes.listar(pasta_dados)
    if itens:
        return itens[0]["id"]
    return sessoes.criar(pasta_dados)["id"]


def responder_stream(handler, corpo):
    """Escreve o SSE direto no wfile. Não devolve resposta JSON."""
    pasta = caminhos.dados()
    ident = str(corpo.get("sessao") or "").strip() or sessao_padrao(pasta)

    handler.send_response(200)
    handler.send_header("Content-Type", "text/event-stream; charset=utf-8")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("X-Accel-Buffering", "no")
    handler.send_header("Connection", "close")
    handler.end_headers()

    def enviar(evento):
        try:
            handler.wfile.write(
                ("data: " + json.dumps(evento, ensure_ascii=False) + "\n\n").encode("utf-8"))
            handler.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            raise ValueError("a interface fechou a conexao")

    try:
        enviar({"tipo": "sessao", "id": ident})
        agente.responder(pasta, ident, corpo.get("mensagem"), enviar,
                         corpo.get("agente") or "")
    except Exception as erro:
        logging.exception("chat falhou: %s", erro)
        try:
            enviar({"tipo": "erro", "mensagem": str(erro)})
        except Exception:
            pass
    finally:
        handler.close_connection = True


def listar_sessoes(consulta):
    return {"sessoes": sessoes.listar(caminhos.dados())}


def criar_sessao(consulta, corpo):
    return sessoes.criar(caminhos.dados(), corpo.get("titulo") or "")


def abrir_sessao(consulta):
    valores = consulta.get("id") or [""]
    ident = valores[0] if isinstance(valores, list) else str(valores)
    return sessoes.ler(caminhos.dados(), ident)


def editar_sessao(consulta, corpo):
    pasta = caminhos.dados()
    ident = corpo.get("id")
    acao = str(corpo.get("acao") or "renomear")
    if acao == "limpar":
        return sessoes.limpar(pasta, ident)
    return sessoes.renomear(pasta, ident, corpo.get("titulo"))


def apagar_sessao(consulta, corpo):
    return sessoes.apagar(caminhos.dados(), corpo.get("id"))
```


## `atenaspy/rotas/estatico.py`

```python
"""Servidor do Atenas: `www/` estático, `/api/*` e token em toda rota.

O token pode chegar por três vias:
  - query `?t=...` (a WebView recebe isso ao abrir) → também deixa um cookie
    HttpOnly para as requisições seguintes;
  - cabeçalho `X-Atenas-Token` (scripts e curl);
  - cookie `atenas_token` (o caso normal depois do primeiro acesso).

Rotas: ver ROTAS_GET/ROTAS_POST abaixo. Uma rota devolve dicionário (vira
JSON) ou a tupla (codigo, bytes, tipo) quando o corpo não é JSON — é o caso
de /api/baixar.
"""

import json
import logging
import mimetypes
import os
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from atenaspy import __version__
from atenaspy.nucleo import caminhos
from atenaspy.nucleo.seguranca import token_confere
from atenaspy.rotas import agentes, arquivos, chat, provedores, sistema, terminal

NOME_COOKIE = "atenas_token"
LIMITE_CORPO = 2 * 1024 * 1024
TIPOS = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".webmanifest": "application/manifest+json",
}


class Handler(BaseHTTPRequestHandler):
    raiz_www = ""
    token = ""
    server_version = "Atenas/" + __version__

    ROTAS_GET = {
        "/api/arquivos": arquivos.listar,
        "/api/arquivo": arquivos.ler,
        "/api/backups": arquivos.backups,
        "/api/baixar": arquivos.baixar,
        "/api/sistema": sistema.sistema,
        "/api/log": sistema.log,
        "/api/provedores": provedores.listar,
        "/api/agentes": agentes.listar,
        "/api/ws/projetos": agentes.listar_projetos,
        "/api/sessoes": chat.listar_sessoes,
        "/api/sessao": chat.abrir_sessao,
    }
    ROTAS_POST = {
        "/api/arquivo": arquivos.gravar,
        "/api/apagar": arquivos.apagar,
        "/api/renomear": arquivos.renomear,
        "/api/pasta": arquivos.criar_pasta,
        "/api/enviar": arquivos.enviar,
        "/api/restaurar": arquivos.restaurar,
        "/api/exec": terminal.executar_shell_http,
        "/api/python": terminal.executar_python_http,
        "/api/reiniciar": sistema.reiniciar,
        "/api/limpar-pyc": sistema.limpar_pyc,
        "/api/navegar": sistema.navegar,
        "/api/provedores": provedores.salvar,
        "/api/provedores/descobrir": provedores.descobrir,
        "/api/provedores/testar": provedores.testar,
        "/api/provedores/usar": provedores.usar,
        "/api/agentes/salvar": agentes.salvar,
        "/api/agentes/apagar": agentes.apagar,
        "/api/sessoes": chat.criar_sessao,
        "/api/sessao": chat.editar_sessao,
        "/api/sessao/apagar": chat.apagar_sessao,
        "/api/chat": chat.responder_stream,
    }

    def log_message(self, formato, *args):
        logging.info(formato, *args)

    # ---------- token ----------

    def _token_recebido(self, consulta):
        """Devolve (token, veio_por_query)."""
        if consulta.get("t"):
            return consulta["t"][0], True
        cabecalho = self.headers.get("X-Atenas-Token")
        if cabecalho:
            return cabecalho, False
        for parte in (self.headers.get("Cookie") or "").split(";"):
            chave, _, valor = parte.strip().partition("=")
            if chave == NOME_COOKIE:
                return valor, False
        return "", False

    def _autoriza(self, consulta):
        recebido, por_query = self._token_recebido(consulta)
        if not token_confere(recebido, self.token):
            self._texto(403, "403 token invalido")
            return None
        return por_query

    def _extras(self, por_query):
        if not por_query:
            return ()
        return ((
            "Set-Cookie",
            "%s=%s; HttpOnly; SameSite=Lax; Path=/" % (NOME_COOKIE, self.token),
        ),)

    # ---------- respostas ----------

    def _responder(self, codigo, corpo, tipo, extras=()):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        for chave, valor in extras:
            self.send_header(chave, valor)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(corpo)

    def _texto(self, codigo, texto):
        self._responder(codigo, texto.encode("utf-8"), "text/plain; charset=utf-8")

    def _json(self, codigo, dados, extras=()):
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self._responder(codigo, corpo, "application/json; charset=utf-8", extras)

    def _api(self, acao, extras=()):
        """Executa uma rota convertendo exceção em resposta (JSON ou bytes)."""
        try:
            resultado = acao()
            codigo = 200
        except caminhos.CaminhoInvalido as erro:
            codigo, resultado = 400, {"erro": str(erro)}
        except FileNotFoundError as erro:
            codigo, resultado = 404, {"erro": str(erro)}
        except PermissionError as erro:
            codigo, resultado = 403, {"erro": str(erro)}
        except (IsADirectoryError, NotADirectoryError, ValueError) as erro:
            codigo, resultado = 400, {"erro": str(erro)}
        except OSError as erro:
            codigo, resultado = 500, {"erro": str(erro)}

        if isinstance(resultado, tuple) and len(resultado) == 3:
            self._responder(codigo, resultado[1], resultado[2], extras)
        else:
            self._json(codigo, resultado, extras)

    # ---------- corpo ----------

    def _descartar_corpo(self):
        """Consome o corpo sem interpretar: necessário antes de responder cedo
        (keep-alive), senão o próximo pedido na mesma conexão lê lixo."""
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return
        if 0 < tamanho <= LIMITE_CORPO:
            self.rfile.read(tamanho)

    def _corpo_json(self):
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise ValueError("Content-Length invalido")
        if tamanho <= 0:
            raise ValueError("corpo vazio")
        if tamanho > LIMITE_CORPO:
            raise ValueError("corpo grande demais")
        bruto = self.rfile.read(tamanho)
        try:
            dados = json.loads(bruto.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as erro:
            raise ValueError("JSON invalido: %s" % erro)
        if not isinstance(dados, dict):
            raise ValueError("JSON deve ser um objeto")
        return dados

    # ---------- métodos ----------

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        partes = urllib.parse.urlsplit(self.path)
        consulta = urllib.parse.parse_qs(partes.query)
        por_query = self._autoriza(consulta)
        if por_query is None:
            return
        extras = self._extras(por_query)
        rota = partes.path

        if rota == "/api/ping":
            self._json(200, {
                "ok": True,
                "app": "atenas",
                "versao": __version__,
                "porta": self.server.server_address[1],
            }, extras)
            return

        if rota in self.ROTAS_GET:
            self._api(lambda: self.ROTAS_GET[rota](consulta), extras)
            return

        self._estatico(rota, extras)

    def do_POST(self):
        partes = urllib.parse.urlsplit(self.path)
        consulta = urllib.parse.parse_qs(partes.query)
        por_query = self._autoriza(consulta)
        if por_query is None:
            return
        extras = self._extras(por_query)
        rota = partes.path

        if rota not in self.ROTAS_POST:
            self._texto(405, "405 metodo nao permitido")
            return
        if rota == "/api/reiniciar":
            if not sistema.pode_reiniciar():
                self._json(400, {"erro": "reiniciar so faz sentido dentro do APK "
                                        "(aqui: feche e abra o app)"}, extras)
                return
            try:
                dados = self._corpo_json()
            except ValueError:
                dados = {}
            # responde antes de encerrar/recriar, senão a conexão morre
            self._json(200, {"ok": True, "acao": "reiniciar"}, extras)
            try:
                self.ROTAS_POST[rota](consulta, dados)
            except Exception as erro:
                logging.exception("reiniciar falhou: %s", erro)
            return
        try:
            dados = self._corpo_json()
        except ValueError as erro:
            self._json(400, {"erro": str(erro)}, extras)
            return
        if rota == "/api/chat":
            chat.responder_stream(self, dados)
            return
        self._api(lambda: self.ROTAS_POST[rota](consulta, dados), extras)

    def _estatico(self, rota, extras):
        if rota in ("", "/"):
            rota = "/index.html"
        raiz = os.path.realpath(self.raiz_www)
        pedido = urllib.parse.unquote(rota).lstrip("/")
        alvo = os.path.realpath(os.path.join(raiz, pedido))
        if alvo != raiz and not alvo.startswith(raiz + os.sep):
            self._texto(404, "404")
            return
        if not os.path.isfile(alvo):
            self._texto(404, "404")
            return
        extensao = os.path.splitext(alvo)[1].lower()
        tipo = TIPOS.get(extensao) or mimetypes.guess_type(alvo)[0] or "application/octet-stream"
        with open(alvo, "rb") as arquivo:
            corpo = arquivo.read()
        self._responder(200, corpo, tipo, extras)


def criar_servidor(host, porta, raiz_www, token):
    """ThreadingHTTPServer com o handler já ligado a www/ e ao token."""
    classe = type("HandlerAtenas", (Handler,), {"raiz_www": raiz_www, "token": token})
    servidor = ThreadingHTTPServer((host, porta), classe)
    servidor.daemon_threads = True
    return servidor
```


## `atenaspy/rotas/provedores.py`

```python
"""Provedores de API: listar, salvar/remover e descobrir modelos."""

from atenaspy.nucleo import caminhos
from atenaspy.nucleo import config, provedor


def listar(consulta):
    return config.publico(caminhos.dados())


def salvar(consulta, corpo):
    return config.salvar_provedor(caminhos.dados(), corpo)


def descobrir(consulta, corpo):
    pasta = caminhos.dados()
    ident = str(corpo.get("id") or "").strip()
    if not ident:
        raise ValueError("salve o provedor antes de descobrir modelos")
    ok, modelos, mensagem = provedor.modelos(pasta, ident)
    return {"id": ident, "ok": ok, "modelos": modelos[:200], "mensagem": mensagem}


def usar(consulta, corpo):
    """Define o modelo em uso ('pid/modelo')."""
    return {"modelo": config.definir_modelo(caminhos.dados(), corpo.get("modelo"))}


def testar(consulta, corpo):
    pasta = caminhos.dados()
    ident = str(corpo.get("id") or "").strip()
    if not ident:
        raise ValueError("salve o provedor antes de testar")
    return provedor.testar(pasta, ident, corpo.get("modelo") or "")
```


## `atenaspy/rotas/sistema.py`

```python
"""Rotas de sistema: estado, log, reiniciar o app, limpar .pyc e navegar.

`reiniciar` e `navegar` dependem do Android (pyjnius). Fora do APK devolvem
erro explicando, em vez de fingir que funcionaram.
"""

import logging
import os
import platform
import shutil
import sys
import threading
import time

from atenaspy import __version__
from atenaspy.nucleo import caminhos

INICIO = time.time()
NOME_LOG = "atenas.log"
LIMITE_LOG = 200


def _android():
    return bool(os.environ.get("ANDROID_ARGUMENT") or os.environ.get("ANDROID_PRIVATE"))


def _atividade():
    from jnius import autoclass
    return autoclass("org.kivy.android.PythonActivity").mActivity


def pode_reiniciar():
    """Só faz sentido no APK; no Termux o usuário reinicia o processo à mão."""
    return _android()


def sistema(consulta):
    raiz = caminhos.raiz()
    uso = shutil.disk_usage(raiz)
    return {
        "app": "atenas",
        "versao": __version__,
        "modo": "apk" if _android() else "termux",
        "python": platform.python_version(),
        "plataforma": sys.platform,
        "arch": platform.machine(),
        "livre_mb": round(uso.free / (1024 * 1024), 1),
        "total_mb": round(uso.total / (1024 * 1024), 1),
        "uptime_s": round(time.time() - INICIO),
    }


def log(consulta):
    caminho = os.path.join(caminhos.dados(), NOME_LOG)
    try:
        with open(caminho, encoding="utf-8", errors="replace") as arquivo:
            linhas = arquivo.readlines()
    except OSError:
        linhas = []
    return {"arquivo": "dados/" + NOME_LOG, "linhas": [l.rstrip("\n") for l in linhas[-LIMITE_LOG:]]}


def limpar_pyc(consulta, corpo):
    removidos = 0
    raiz = caminhos.raiz()
    for pasta, subpastas, arquivos in os.walk(raiz):
        if ".buildozer" in subpastas:
            subpastas.remove(".buildozer")
        for nome in list(subpastas):
            if nome == "__pycache__":
                alvo = os.path.join(pasta, nome)
                for interno in os.listdir(alvo):
                    os.remove(os.path.join(alvo, interno))
                    removidos += 1
                os.rmdir(alvo)
                subpastas.remove(nome)
        for nome in arquivos:
            if nome.endswith(".pyc"):
                os.remove(os.path.join(pasta, nome))
                removidos += 1
    return {"removidos": removidos}


def _sair_do_processo(atraso=0.5):
    """Encerra o processo: garantia de que o código novo será carregado."""
    def sair():
        logging.info("reiniciar: encerrando o processo")
        os._exit(0)

    threading.Timer(atraso, sair).start()


def reiniciar(consulta, corpo):
    """modo 'processo' (padrão, garantido) ou 'recreate' (rápido, pode não recarregar)."""
    if not _android():
        raise ValueError("reiniciar so faz sentido dentro do APK (aqui: feche e abra o app)")
    modo = str((corpo or {}).get("modo") or "processo")
    limpeza = limpar_pyc(consulta, {})
    if modo == "recreate":
        atividade = _atividade()
        if atividade is None:
            raise ValueError("atividade Android indisponivel")
        atividade.recreate()
        return {"ok": True, "acao": "recreate", "removidos": limpeza["removidos"]}
    _sair_do_processo(atraso=1.0)
    return {"ok": True, "acao": "processo", "removidos": limpeza["removidos"]}


def navegar(consulta, corpo):
    url = str(corpo.get("url") or "").strip()
    if not url:
        raise ValueError("informe a url")
    if not url.startswith(("http://", "https://")):
        raise ValueError("so http:// ou https://")
    if not _android():
        raise ValueError("navegar pela WebView so existe dentro do APK")
    from jnius import autoclass
    autoclass("org.kivy.android.PythonActivity").loadUrl(url)
    return {"ok": True, "url": url}
```


## `atenaspy/rotas/terminal.py`

```python
"""Rotas de execução: shell e Python. Embrulho fino sobre `nucleo.runtime`."""

from atenaspy.nucleo import caminhos, runtime
from atenaspy.rotas import sistema

# Comandos internos do terminal (não são shell: são ações do app).
# Nome único, sem apelidos: no Atenas o servidor não existe separado do app.
REINICIAR = ("reiniciar",)
LIMPAR_PYC = ("limpar-pyc",)

# Nomes antigos: em vez de cair no shell e responder "inaccessible or not found",
# o terminal explica qual é o comando certo.
REMOVIDOS = {
    "reiniciar_servidor": "reiniciar",
    "reiniciar-app": "reiniciar",
    "reiniciar_app": "reiniciar",
    "reiniciar.old": "reiniciar",
    "limpar_pyc": "limpar-pyc",
    "limparpyc": "limpar-pyc",
}


def executar_shell_http(consulta, corpo):
    cmd = str(corpo.get("cmd") or "").strip()
    baixo = cmd.lower()

    if baixo in REMOVIDOS:
        certo = REMOVIDOS[baixo]
        return {"codigo": 1, "estourou": False, "segundos": 0.0,
                "saida": "comando removido: %s\nuse: %s\n" % (cmd, certo)}

    if baixo in LIMPAR_PYC:
        limpeza = sistema.limpar_pyc(consulta, {})
        return {"codigo": 0, "estourou": False, "segundos": 0.0,
                "saida": "removidos %d .pyc\n" % limpeza["removidos"]}

    if baixo in REINICIAR:
        if not sistema.pode_reiniciar():
            return {"codigo": 1, "estourou": False, "segundos": 0.0,
                    "saida": "reiniciar so funciona dentro do APK "
                             "(aqui no Termux: Ctrl+C e rode de novo)\n"}
        limpeza = sistema.limpar_pyc(consulta, {})
        sistema._sair_do_processo(atraso=1.0)
        return {"codigo": 0, "estourou": False, "segundos": 0.0,
                "saida": "removidos %d .pyc\nreiniciando: o app vai fechar, abra de novo\n"
                         % limpeza["removidos"]}

    return runtime.executar_shell(
        corpo.get("cmd"),
        prazo=corpo.get("prazo"),
        cwd=caminhos.raiz(),
    )


def executar_python_http(consulta, corpo):
    return runtime.executar_python(
        corpo.get("codigo"),
        prazo=corpo.get("prazo"),
    )
```


---

# 4. Fachada e servidor

## `atenaspy/__init__.py`

```python
"""Atenas — agente de bolso que roda dentro do próprio APK."""

__version__ = "0.1.0-f0"
```


## `atenaspy/ferramentas.py`

```python
"""Fachada das ferramentas do Atenas.

É o único lugar que a interface e o agente precisam conhecer: arquivos,
execução, provedores, agentes e projetos. Cada item é implementado no módulo
específico; aqui só se reexporta, para não duplicar regra.
"""

from atenaspy.nucleo import agentes, config, projetos, provedor, runtime
from atenaspy.rotas import arquivos as _arquivos

# arquivos
listar = _arquivos.listar
ler = _arquivos.ler
gravar = _arquivos.gravar
criar_pasta = _arquivos.criar_pasta
renomear = _arquivos.renomear
apagar = _arquivos.apagar
baixar = _arquivos.baixar
enviar = _arquivos.enviar
backups = _arquivos.backups
restaurar = _arquivos.restaurar

# execução
executar_shell = runtime.executar_shell
executar_python = runtime.executar_python

# provedores
ler_config = config.ler
publico = config.publico
salvar_provedor = config.salvar_provedor
remover_provedor = config.remover_provedor
definir_modelo = config.definir_modelo
modelos_disponiveis = config.modelos_disponiveis
resolver_modelo = config.resolver_modelo
descobrir_modelos = provedor.modelos

# agentes e projetos
listar_agentes = agentes.listar
obter_agente = agentes.obter
salvar_agente = agentes.salvar
apagar_agente = agentes.apagar
ferramentas_do_modo = agentes.ferramentas_do_modo
listar_projetos = projetos.listar
```


## `atenaspy/servidor.py`

```python
"""Sobe o servidor local do Atenas.

Há uma única entrada (main.py), que decide entre Termux/desktop e APK.
"""

from atenaspy.nucleo import caminhos
from atenaspy.nucleo.seguranca import ler_ou_criar_token
from atenaspy.rotas.estatico import criar_servidor

PORTA_PADRAO = 5002
HOST = "127.0.0.1"


def subir(porta=PORTA_PADRAO, host=HOST):
    """Sobe o servidor e devolve (servidor, url_com_token)."""
    mapa = caminhos.garantir()
    token = ler_ou_criar_token(mapa["dados"] + "/token")
    servidor = criar_servidor(host, porta, mapa["www"], token)
    real = servidor.server_address[1]
    return servidor, "http://%s:%d/?t=%s" % (host, real, token)
```


---

# 5. Front-end (www)

## `www/app.js`

```javascript
"use strict";

// Editor mínimo do próprio app: listar uma pasta, abrir e salvar um arquivo.
// O token vive no cookie HttpOnly, colocado pelo servidor quando a WebView
// abriu /?t=... — por isso nenhuma requisição aqui precisa carregá-lo.

const estado = { dir: "", arquivo: null };

const elDir = document.getElementById("dir");
const elLista = document.getElementById("lista");
const elArquivo = document.getElementById("arquivo");
const elConteudo = document.getElementById("conteudo");
const elStatus = document.getElementById("status");
const btSalvar = document.getElementById("salvar");
const btSubir = document.getElementById("subir");
const btRecarregar = document.getElementById("recarregar");

function status(texto) {
  elStatus.textContent = texto;
  if (texto) {
    clearTimeout(status.timer);
    status.timer = setTimeout(() => { elStatus.textContent = ""; }, 4000);
  }
}

async function pedir(url, opcoes) {
  const resposta = await fetch(url, Object.assign({ credentials: "same-origin" }, opcoes));
  let dados = null;
  try { dados = await resposta.json(); } catch (erro) { dados = null; }
  if (!resposta.ok) {
    throw new Error((dados && dados.erro) || ("HTTP " + resposta.status));
  }
  return dados;
}

function itemDaLista(entrada) {
  const botao = document.createElement("button");
  botao.className = "item" + (entrada.pasta ? " pasta" : "");
  botao.textContent = entrada.pasta ? entrada.nome + "/" : entrada.nome;
  botao.addEventListener("click", () => {
    if (entrada.pasta) { carregarPasta(entrada.caminho); } else { abrirArquivo(entrada.caminho); }
  });
  return botao;
}

async function carregarPasta(dir) {
  try {
    const dados = await pedir("/api/arquivos?dir=" + encodeURIComponent(dir));
    estado.dir = dados.dir;
    elDir.textContent = "/" + dados.dir;
    elLista.textContent = "";
    for (const entrada of dados.itens) { elLista.appendChild(itemDaLista(entrada)); }
    btSubir.disabled = !dados.dir;
  } catch (erro) {
    status("erro: " + erro.message);
  }
}

async function abrirArquivo(caminho) {
  try {
    const dados = await pedir("/api/arquivo?caminho=" + encodeURIComponent(caminho));
    estado.arquivo = dados.caminho;
    elArquivo.textContent = dados.caminho;
    elConteudo.value = dados.conteudo;
    elConteudo.disabled = false;
    btSalvar.disabled = false;
    status("");
  } catch (erro) {
    status("erro: " + erro.message);
  }
}

async function salvar() {
  if (!estado.arquivo) { return; }
  try {
    await pedir("/api/arquivo", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ caminho: estado.arquivo, conteudo: elConteudo.value }),
    });
    status("salvo: " + estado.arquivo);
  } catch (erro) {
    status("erro ao salvar: " + erro.message);
  }
}

function pastaAcima() {
  const partes = estado.dir.split("/").filter(Boolean);
  partes.pop();
  carregarPasta(partes.join("/"));
}

btSalvar.addEventListener("click", salvar);
btSubir.addEventListener("click", pastaAcima);
btRecarregar.addEventListener("click", () => location.reload());
elConteudo.addEventListener("keydown", (evento) => {
  if ((evento.ctrlKey || evento.metaKey) && evento.key === "s") {
    evento.preventDefault();
    salvar();
  }
});

carregarPasta("");
```


## `www/backend.html`

```html
<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Backend · Atenas</title>
  <link rel="stylesheet" href="/css/base.css">
</head>
<body>
  <header>
    <a class="voltar" href="/">← Início</a><h1>Backend</h1>
    <span id="dir" class="status"></span>
    <div class="direita"><span id="status" class="status"></span></div>
  </header>
  <main>
    <nav id="lista" class="lista"></nav>
    <section class="coluna">
      <div class="barra">
        <span id="nome" class="nome">nenhum arquivo</span>
        <button id="salvar" disabled>Salvar</button>
      </div>
      <textarea id="texto" spellcheck="false" placeholder="Escolha um arquivo à esquerda." disabled></textarea>
    </section>
  </main>
    <section class="coluna" style="border-top:1px solid var(--borda)">
      <div class="barra">
        <span class="nome">log do servidor (dados/atenas.log)</span>
        <button id="atualizarLog">Atualizar</button>
        <button id="limparPyc">Limpar .pyc</button>
        <button id="reiniciar" class="primario">Reiniciar app</button>
        <button id="reiniciarProcesso" title="fecha o app; abra de novo">Reiniciar (fechar)</button>
      </div>
      <pre id="log" style="max-height:32vh">(carregando)</pre>
    </section>
  <script src="/js/api.js"></script>
  <script src="/js/arquivos.js"></script>
  <script src="/js/backend.js"></script>
</body>
</html>
```


## `www/chat.html`

```html
<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Chat · Atenas</title>
  <link rel="stylesheet" href="/css/base.css">
</head>
<body>
  <header>
    <a class="voltar" href="/">← Início</a><h1>Chat</h1>
    <select id="agentes" title="Agente" style="max-width:170px"></select>
    <select id="sessoes" title="Sessões" style="max-width:190px"></select>
    <div class="direita">
      <button id="nova" title="Nova conversa">Nova</button>
      <button id="limpar" title="Limpar mensagens">Limpar</button>
      <button id="apagar" title="Apagar sessão">Apagar</button>
      <span id="status" class="status"></span>
    </div>
  </header>

  <main class="coluna">
    <div id="conversa" class="conversa">
      <p class="aviso" id="vazio">Cadastre um provedor em <a href="/config.html">API</a> e escreva a primeira mensagem.</p>
    </div>
    <div class="campo">
      <textarea id="mensagem" rows="2" placeholder="peça algo ao agente... (Enter envia, Shift+Enter quebra linha)"></textarea>
      <button id="enviar" class="primario">Enviar</button>
    </div>
  </main>

  <script src="/js/api.js"></script>
  <script src="/js/chat.js"></script>
</body>
</html>
```


## `www/config.html`

```html
<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Configurações · Atenas</title>
  <link rel="stylesheet" href="/css/base.css">
</head>
<body>
  <header>
    <a class="voltar" href="/">← Início</a><h1>Configurações</h1>
    <div class="direita"><span id="status" class="status"></span></div>
  </header>

  <main class="coluna">
    <div class="cfg-abas">
      <button class="cfg-aba ativo" data-aba="provedores">Provedores</button>
      <button class="cfg-aba" data-aba="agentes">Agentes</button>
    </div>

    <!-- ---------- PROVEDORES ---------- -->
    <section id="painel-provedores" class="cfg-corpo">
      <div class="cfg-lista">
        <div class="cfg-lista-cab"><span>Provedores</span>
          <button id="provNovo" title="Adicionar provedor">+</button>
        </div>
        <div id="provItens" class="cfg-itens"></div>
      </div>

      <div class="cfg-form">
        <div id="provVazio" class="cfg-vazio">Escolha um provedor ou toque em + para adicionar.</div>
        <div id="provCampos" class="cfg-campos" hidden>
          <label class="cfg-lin">Nome<input id="pNome" autocomplete="off"></label>
          <label class="cfg-lin">Tipo de API
            <select id="pTipo">
              <option value="openai">Compatível com OpenAI</option>
              <option value="anthropic">Anthropic (Claude)</option>
            </select>
          </label>
          <label class="cfg-lin">Endereço da API<input id="pUrl" autocomplete="off"></label>
          <label class="cfg-lin">Chave da API
            <input id="pChave" type="password" autocomplete="new-password">
            <span class="cfg-dica">A chave nunca volta para a tela. Deixe vazio para manter a guardada.</span>
          </label>
          <label class="cfg-lin">Modelos
            <textarea id="pModelos" rows="4" spellcheck="false"></textarea>
            <span class="cfg-dica">Um por linha, ou separados por vírgula.</span>
          </label>
          <div class="cfg-grade">
            <label class="cfg-lin">Máximo de tokens por resposta
              <input id="pMaxTokens" type="number" min="0">
            </label>
            <label class="cfg-lin">Janela de contexto (só para o medidor)
              <input id="pContexto" type="number" min="1000">
            </label>
            <label class="cfg-lin" id="linPensamento">Raciocínio
              <select id="pPensamento"><option value="1">Ligado</option><option value="0">Desligado</option></select>
            </label>
            <label class="cfg-lin" id="linFormato" hidden>Formato do raciocínio
              <select id="pFormato">
                <option value="nenhum">Não enviar (padrão)</option>
                <option value="deepseek">DeepSeek (thinking)</option>
                <option value="openrouter">OpenRouter (reasoning)</option>
              </select>
            </label>
            <label class="cfg-lin" id="linTemperatura" hidden>Temperatura
              <input id="pTemperatura" type="number" min="0" max="2" step="0.1" placeholder="Padrão da API">
              <span class="cfg-dica">Vazio usa o padrão. A DeepSeek ignora com o raciocínio ligado.</span>
            </label>
            <label class="cfg-lin">Resposta em fluxo (stream)
              <select id="pStream">
                <option value="">Padrão do sistema</option>
                <option value="1">Ligado</option>
                <option value="0">Desligado</option>
              </select>
            </label>
          </div>
          <div class="cfg-acoes">
            <button id="pSalvar" class="primario">Salvar</button>
            <button id="pDescobrir">Descobrir modelos</button>
            <button id="pTestar">Testar</button>
            <button id="pRemover" class="perigo" hidden>Remover</button>
            <span id="pStatus" class="status"></span>
          </div>
          <pre id="pTeste" class="cfg-dica" style="display:none;white-space:pre-wrap;background:#0c0e12;padding:8px;border-radius:8px;border:1px solid var(--borda)"></pre>
        </div>
      </div>
    </section>

    <!-- ---------- AGENTES ---------- -->
    <section id="painel-agentes" class="cfg-corpo" hidden>
      <div class="cfg-ag-lista">
        <div class="cfg-lista-cab"><span>Seus agentes</span>
          <button id="agNovo" title="Novo agente">+</button>
        </div>
        <div id="agItens" class="cfg-itens"></div>
      </div>

      <div class="cfg-form">
        <div id="agVazio" class="cfg-vazio">Escolha um agente ou toque em + para criar.</div>
        <div id="agCampos" class="cfg-campos" hidden>
          <label class="cfg-lin">Nome<input id="aNome" autocomplete="off"></label>
          <label class="cfg-lin">Identidade (jeito de trabalhar)
            <textarea id="aIdentidade" rows="8" spellcheck="false"></textarea>
            <span class="cfg-dica">Texto curto: ele entra em toda mensagem e gasta token. <b id="aContagem"></b></span>
          </label>
          <div class="cfg-grade">
            <label class="cfg-lin">Modelo<select id="aModelo"></select></label>
            <label class="cfg-lin">Modo
              <select id="aModo">
                <option value="minimo">Mínimo</option>
                <option value="medio">Médio (só navegar e responder)</option>
                <option value="total">Total (executa tudo)</option>
              </select>
            </label>
          </div>
          <div class="cfg-lin">Projetos vinculados
            <div id="aProjetos" class="cfg-ag-projs"></div>
            <span class="cfg-dica">O agente só enxerga os projetos marcados (subpastas de workspace/).</span>
          </div>
          <div class="cfg-acoes">
            <button id="aSalvar" class="primario">Salvar</button>
            <button id="aRemover" class="perigo" hidden>Remover</button>
            <span id="aStatus" class="status"></span>
          </div>
        </div>
      </div>
    </section>
  </main>

  <script src="/js/api.js"></script>
  <script src="/js/config.js"></script>
</body>
</html>
```


## `www/estilo.css`

```css
:root {
  --fundo: #14161a;
  --painel: #1b1e24;
  --borda: #2a2f38;
  --texto: #e6e8eb;
  --fraco: #8d97a5;
  --acento: #4c8dff;
}

* { box-sizing: border-box; }

body {
  margin: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--fundo);
  color: var(--texto);
  font: 14px/1.45 system-ui, -apple-system, Roboto, sans-serif;
}

header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  background: var(--painel);
  border-bottom: 1px solid var(--borda);
}

.dir { color: var(--fraco); font-family: ui-monospace, monospace; overflow: hidden; text-overflow: ellipsis; }
.status { margin-left: auto; color: var(--fraco); font-size: 12px; }

main { flex: 1; display: flex; min-height: 0; }

nav {
  width: 38%;
  max-width: 320px;
  overflow: auto;
  border-right: 1px solid var(--borda);
  padding: 4px 0;
}

.item {
  display: block;
  width: 100%;
  padding: 7px 10px;
  border: 0;
  background: none;
  color: var(--texto);
  text-align: left;
  font: inherit;
  cursor: pointer;
}

.item:hover { background: #232833; }
.item.pasta { color: var(--acento); }
.item.ativo { background: #263042; }

.editor { flex: 1; display: flex; flex-direction: column; min-width: 0; }

.barra {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 8px;
  border-bottom: 1px solid var(--borda);
}

.arquivo { color: var(--fraco); font-family: ui-monospace, monospace; overflow: hidden; text-overflow: ellipsis; }

button {
  padding: 5px 10px;
  border: 1px solid var(--borda);
  border-radius: 6px;
  background: #232833;
  color: var(--texto);
  font: inherit;
  cursor: pointer;
}

button:disabled { opacity: .45; cursor: default; }
#salvar:not(:disabled) { border-color: var(--acento); }

#conteudo {
  flex: 1;
  width: 100%;
  padding: 10px;
  border: 0;
  resize: none;
  background: var(--fundo);
  color: var(--texto);
  font-family: ui-monospace, monospace;
  font-size: 13px;
  white-space: pre;
  overflow: auto;
}

#conteudo:focus { outline: none; }
```


## `www/frontend.html`

```html
<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Frontend · Atenas</title>
  <link rel="stylesheet" href="/css/base.css">
</head>
<body>
  <header>
    <a class="voltar" href="/">← Início</a><h1>Frontend</h1>
    <span id="dir" class="status"></span>
    <div class="direita"><span id="status" class="status"></span></div>
  </header>
  <main>
    <nav id="lista" class="lista"></nav>
    <section class="coluna">
      <div class="barra">
        <span id="nome" class="nome">nenhum arquivo</span>
        <button id="salvar" disabled>Salvar</button>
        <button id="abrir" disabled>Abrir</button>
        <button id="recarregar">Recarregar</button>
      </div>
      <textarea id="texto" spellcheck="false" placeholder="Escolha um arquivo à esquerda." disabled></textarea>
    </section>
  </main>
  <script src="/js/api.js"></script>
  <script src="/js/arquivos.js"></script>
  <script src="/js/frontend.js"></script>
</body>
</html>
```


## `www/index.html`

```html
<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Atenas</title>
  <link rel="stylesheet" href="/css/base.css">
</head>
<body>
  <header>
    <h1>Atenas</h1>
    <div class="direita"><span id="status" class="status"></span></div>
  </header>

  <main class="coluna" style="overflow:auto">
    <nav class="grade" aria-label="O que abrir">
      <a class="cartao" href="/terminal.html"><img src="/icones/terminal.svg" alt=""><span>Terminal</span></a>
      <a class="cartao" href="/navegador.html"><img src="/icones/navegador.svg" alt=""><span>Navegador</span></a>
      <a class="cartao" href="/workspace.html"><img src="/icones/workspace.svg" alt=""><span>Workspace</span></a>
      <a class="cartao" href="/backend.html"><img src="/icones/backend.svg" alt=""><span>Backend</span></a>
      <a class="cartao" href="/frontend.html"><img src="/icones/frontend.svg" alt=""><span>Frontend</span></a>
      <a class="cartao" href="/chat.html"><img src="/icones/chat.svg" alt=""><span>Chat</span></a>
      <a class="cartao" href="/config.html"><img src="/icones/config.svg" alt=""><span>API</span></a>
    </nav>

    <section class="painel">
      <h2>Sistema</h2>
      <div id="dados" class="dados"></div>
    </section>
  </main>

  <script src="/js/api.js"></script>
  <script src="/js/inicio.js"></script>
</body>
</html>
```


## `www/navegador.html`

```html
<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Navegador · Atenas</title>
  <link rel="stylesheet" href="/css/base.css">
</head>
<body>
  <header>
    <a class="voltar" href="/">← Início</a><h1>Navegador</h1>
    <div class="direita"><span id="status" class="status"></span></div>
  </header>
  <main class="coluna">
    <div class="campo">
      <input id="interno" placeholder="/index.html" autocomplete="off" spellcheck="false">
      <button id="abrirInterno">Abrir</button>
    </div>
    <div class="campo">
      <input id="externo" placeholder="https://exemplo.com" autocomplete="off" spellcheck="false">
      <button id="abrirExterno">Abrir no app</button>
    </div>
    <iframe id="quadro" src="/" title="Navegador" style="flex:1;width:100%;border:0;background:#fff"></iframe>
  </main>
  <script src="/js/api.js"></script>
  <script src="/js/navegador.js"></script>
</body>
</html>
```


## `www/terminal.html`

```html
<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Terminal · Atenas</title>
  <link rel="stylesheet" href="/css/base.css">
</head>
<body>
  <header>
    <a class="voltar" href="/">← Início</a><h1>Terminal</h1>
    <div class="direita"><span id="status" class="status"></span></div>
  </header>
  <main class="coluna">
    <div class="campo">
      <input id="cmd" placeholder="ls -la · pwd · cat main.py · reiniciar" autocomplete="off" autocapitalize="off" spellcheck="false">
      <button id="executar" class="primario">Executar</button>
      <button id="limpar">Limpar</button>
    </div>
    <pre id="saida">digite um comando. ↑/↓ repetem o histórico.</pre>
  </main>
  <script src="/js/api.js"></script>
  <script src="/js/terminal.js"></script>
</body>
</html>
```


## `www/workspace.html`

```html
<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Workspace · Atenas</title>
  <link rel="stylesheet" href="/css/base.css">
</head>
<body>
  <header>
    <a class="voltar" href="/">← Início</a><h1>Workspace</h1>
    <span id="dir" class="status"></span>
    <div class="direita"><span id="status" class="status"></span></div>
  </header>
  <main>
    <nav id="lista" class="lista"></nav>
    <section class="coluna">
      <div class="barra">
        <span id="nome" class="nome">nenhum arquivo</span>
        <button id="salvar" disabled>Salvar</button>
      </div>
      <div class="barra">
        <input id="novoNome" placeholder="nome do arquivo ou pasta" style="max-width:240px">
        <button id="criarArquivo">Novo</button>
        <button id="criarPasta">Nova pasta</button>
        <button id="renomear">Renomear</button>
        <button id="apagar">Apagar</button>
        <button id="baixar">Baixar</button>
        <label class="botao" style="margin:0">Enviar<input id="arquivo" type="file" hidden></label>
      </div>
      <div class="campo">
        <input id="base64" placeholder="ou cole o conteúdo em base64 (para binário)" autocomplete="off" spellcheck="false">
        <button id="enviarBase64">Enviar base64</button>
      </div>
      <textarea id="texto" spellcheck="false" placeholder="Escolha um arquivo à esquerda." disabled></textarea>
    </section>
  </main>
  <script src="/js/api.js"></script>
  <script src="/js/arquivos.js"></script>
  <script src="/js/workspace.js"></script>
</body>
</html>
```


## `www/css/base.css`

```css
:root {
  --fundo: #111318; --painel: #1a1d24; --painel2: #222732; --borda: #2b313d;
  --texto: #e7e9ee; --fraco: #8f99a8; --acento: #4c8dff; --ok: #38c172; --erro: #ff6b6b;
}
* { box-sizing: border-box; }
html, body { height: 100%; }
body {
  margin: 0; display: flex; flex-direction: column; background: var(--fundo);
  color: var(--texto); font: 14px/1.45 system-ui, -apple-system, Roboto, sans-serif;
}
header {
  display: flex; align-items: center; gap: 10px; padding: 10px 12px;
  background: var(--painel); border-bottom: 1px solid var(--borda);
}
header h1 { font-size: 15px; margin: 0; font-weight: 600; }
header .voltar { color: var(--acento); text-decoration: none; font-size: 13px; }
header .direita { margin-left: auto; display: flex; gap: 8px; align-items: center; }
main { flex: 1; min-height: 0; display: flex; }
.coluna { flex: 1; min-width: 0; display: flex; flex-direction: column; }
button, .botao {
  padding: 6px 11px; border: 1px solid var(--borda); border-radius: 7px;
  background: var(--painel2); color: var(--texto); font: inherit; cursor: pointer; text-decoration: none;
}
button:hover, .botao:hover { border-color: var(--acento); }
button:disabled { opacity: .45; cursor: default; border-color: var(--borda); }
button.primario { border-color: var(--acento); }
input, textarea, select {
  background: var(--fundo); color: var(--texto); border: 1px solid var(--borda);
  border-radius: 7px; padding: 7px 9px; font: inherit; width: 100%;
}
textarea { font-family: ui-monospace, monospace; font-size: 13px; resize: none; }
pre {
  margin: 0; padding: 10px; background: #0c0e12; color: #d7dbe2; overflow: auto; flex: 1;
  font-family: ui-monospace, monospace; font-size: 12.5px; white-space: pre-wrap; word-break: break-word;
}
.status { color: var(--fraco); font-size: 12px; }
.status.ok { color: var(--ok); } .status.erro { color: var(--erro); }
.lista { overflow: auto; border-right: 1px solid var(--borda); width: 34%; max-width: 340px; padding: 4px 0; }
.item { display: block; width: 100%; text-align: left; border: 0; background: none; padding: 7px 10px;
  color: var(--texto); font: inherit; cursor: pointer; border-radius: 0; }
.item:hover { background: var(--painel2); }
.item.pasta { color: var(--acento); }
.item.ativo { background: #24304a; }
.barra { display: flex; gap: 8px; align-items: center; padding: 8px; border-bottom: 1px solid var(--borda); flex-wrap: wrap; }
.barra .nome { color: var(--fraco); font-family: ui-monospace, monospace; overflow: hidden; text-overflow: ellipsis; min-width: 90px; flex: 1; }
.campo { padding: 8px; border-bottom: 1px solid var(--borda); display: flex; gap: 8px; }
.grade {
  display: grid; gap: 12px; padding: 14px;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); align-content: start;
}
.cartao {
  display: flex; flex-direction: column; align-items: center; gap: 8px; padding: 16px 8px;
  background: var(--painel); border: 1px solid var(--borda); border-radius: 12px;
  color: var(--texto); text-decoration: none; font-size: 13px;
}
.cartao:hover { border-color: var(--acento); background: var(--painel2); }
.cartao img { width: 30px; height: 30px; opacity: .9; }
.painel { margin: 0 14px 14px; padding: 12px; background: var(--painel); border: 1px solid var(--borda); border-radius: 12px; }
.painel h2 { font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: var(--fraco); margin: 0 0 8px; }
.dados { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 8px 16px; font-size: 12.5px; }
.dados div { color: var(--fraco); }
.dados b { color: var(--texto); font-weight: 500; display: block; font-family: ui-monospace, monospace; }
.aviso { padding: 14px; color: var(--fraco); }
.aviso code { color: var(--texto); }

/* ---------- conversa do agente ---------- */
.conversa { flex: 1; overflow: auto; padding: 12px; display: flex; flex-direction: column; gap: 8px; }
.msg { display: flex; }
.msg .texto {
  max-width: min(680px, 86%); padding: 8px 11px; border-radius: 12px;
  background: var(--painel); border: 1px solid var(--borda);
  white-space: pre-wrap; word-break: break-word;
}
.msg.user { justify-content: flex-end; }
.msg.user .texto { background: #24304a; border-color: #2f3f63; }
.msg.assistant .texto { background: var(--painel2); }
.msg.ferramenta { justify-content: flex-start; }
.msg.ferramenta .texto {
  background: none; border: 1px dashed var(--borda); color: var(--fraco);
  font-family: ui-monospace, monospace; font-size: 12px;
}

/* ---------- paisagem / telas largas ---------- */
@media (orientation: landscape) {
  header { padding: 6px 10px; }
  .lista { width: 28%; }
  .grade { grid-template-columns: repeat(auto-fill, minmax(104px, 1fr)); padding: 10px; }
  .cartao { padding: 12px 6px; }
  #log { max-height: 26vh !important; }
}
@media (orientation: landscape) and (max-height: 420px) {
  header h1 { display: none; }
  .painel { margin: 0 10px 10px; padding: 8px; }
  .barra { padding: 5px 8px; }
}
@media (max-width: 560px) {
  .lista { width: 44%; }
  .msg .texto { max-width: 94%; }
}

/* ---------- configurações (padrão do UruChat, adaptado) ---------- */
.cfg-abas { display: flex; gap: 4px; padding: 4px 12px 0; border-bottom: 1px solid var(--borda); }
.cfg-aba {
  background: none; border: 0; border-bottom: 2px solid transparent;
  color: var(--fraco); padding: 7px 12px; font: inherit; cursor: pointer; border-radius: 0;
}
.cfg-aba.ativo { color: var(--texto); border-bottom-color: var(--acento); }
.cfg-corpo { flex: 1; min-height: 0; display: flex; overflow: auto; }
.cfg-corpo[hidden] { display: none; }
.cfg-lista {
  flex: 0 0 220px; max-width: 100%; border-right: 1px solid var(--borda);
  padding: 10px; display: flex; flex-direction: column; gap: 8px;
}
.cfg-lista-cab { display: flex; align-items: center; justify-content: space-between; color: var(--fraco); font-size: 12px; text-transform: uppercase; letter-spacing: .06em; }
.cfg-itens { display: flex; flex-direction: column; gap: 6px; }
.cfg-prov {
  text-align: left; display: flex; flex-direction: column; gap: 2px;
  background: var(--painel); border: 1px solid var(--borda); border-radius: 9px;
  padding: 8px 10px; color: inherit; font: inherit; cursor: pointer;
}
.cfg-prov.ativo { border-color: var(--acento); background: #24304a; }
.cfg-prov-nome { font-weight: 600; }
.cfg-prov-info { font-size: 12px; color: var(--fraco); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.cfg-vazio { color: var(--fraco); padding: 8px; font-size: 13px; }
.cfg-form { flex: 1 1 320px; min-width: 0; padding: 12px 16px 24px; }
.cfg-campos { display: flex; flex-direction: column; gap: 10px; }
.cfg-campos label { display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: var(--fraco); }
.cfg-campos input, .cfg-campos textarea { font-size: 14px; }
.cfg-dica { font-size: 12px; color: var(--fraco); margin: 6px 0 0; }
.cfg-dica code { color: var(--texto); }
.cfg-acoes { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 12px; }
.cfg-acoes button.perigo { color: var(--erro); border-color: #4a2b2e; }
#resultado, #resultadoAgente { min-height: 18px; }

/* aba Agentes */
.cfg-ag-lista {
  flex: 0 0 220px; max-width: 100%; border-right: 1px solid var(--borda);
  padding: 10px; display: flex; flex-direction: column; gap: 8px;
}
.cfg-ag-projs { display: flex; flex-direction: column; gap: 6px; }
.cfg-ag-projs label { display: flex; align-items: center; gap: 8px; font-size: 14px; color: var(--texto); }
.cfg-ag-projs input { width: auto; min-height: 0; accent-color: var(--acento); }
.cfg-lin { display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: var(--fraco); }
.cfg-lin input, .cfg-lin select, .cfg-lin textarea { font-size: 14px; color: var(--texto); }

.msg.erro .texto { border-color: #5a2b2f; background: #2a1a1d; color: #ffb3b3; }
```


## `www/icones/backend.svg`

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#8f99a8" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 8l-4 4 4 4"/><path d="M15 8l4 4-4 4"/><path d="M13 6l-2 12"/></svg>
```


## `www/icones/chat.svg`

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#8f99a8" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 12a7 7 0 0 1-7 7H9l-4 3v-4.4A7 7 0 0 1 6.5 5.6 7 7 0 0 1 13 5a7 7 0 0 1 7 7z"/><path d="M9 11h6"/><path d="M9 14h4"/></svg>
```


## `www/icones/config.svg`

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#8f99a8" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M12 2.8v2.4M12 18.8v2.4M4.5 7.5l2 1.2M17.5 15.3l2 1.2M4.5 16.5l2-1.2M17.5 8.7l2-1.2"/></svg>
```


## `www/icones/frontend.svg`

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#8f99a8" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2.5" y="4" width="19" height="16" rx="2.5"/><path d="M2.5 9h19"/><circle cx="6" cy="6.5" r=".7" fill="#8f99a8"/><circle cx="8.6" cy="6.5" r=".7" fill="#8f99a8"/></svg>
```


## `www/icones/navegador.svg`

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#8f99a8" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3c2.6 2.4 4 5.6 4 9s-1.4 6.6-4 9c-2.6-2.4-4-5.6-4-9s1.4-6.6 4-9z"/></svg>
```


## `www/icones/terminal.svg`

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#8f99a8" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2.5" y="4" width="19" height="16" rx="2.5"/><path d="M6.5 9.5l3 2.5-3 2.5"/><path d="M12.5 15h5"/></svg>
```


## `www/icones/workspace.svg`

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#8f99a8" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7.5A1.5 1.5 0 0 1 4.5 6h4l2 2.5h9A1.5 1.5 0 0 1 21 10v7.5A1.5 1.5 0 0 1 19.5 19h-15A1.5 1.5 0 0 1 3 17.5z"/></svg>
```


## `www/js/api.js`

```javascript
"use strict";

// Uma porta só para HTTP: o cookie HttpOnly já foi posto pelo servidor quando
// a WebView abriu /?t=..., então nada aqui carrega token na mão.
const Atenas = (() => {
  async function pedir(caminho, opcoes = {}) {
    const resposta = await fetch(caminho, Object.assign({ credentials: "same-origin" }, opcoes));
    const tipo = resposta.headers.get("Content-Type") || "";
    if (!resposta.ok) {
      let detalhe = "HTTP " + resposta.status;
      if (tipo.includes("json")) {
        try { const dados = await resposta.json(); detalhe = dados.erro || detalhe; } catch (e) { /* mantém */ }
      }
      throw new Error(detalhe);
    }
    return tipo.includes("json") ? resposta.json() : resposta;
  }

  function enviar(caminho, corpo) {
    return pedir(caminho, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(corpo || {}),
    });
  }

  function status(elemento, texto, tipo) {
    elemento.textContent = texto || "";
    elemento.className = "status" + (tipo ? " " + tipo : "");
    if (texto) {
      clearTimeout(elemento._t);
      elemento._t = setTimeout(() => { elemento.textContent = ""; elemento.className = "status"; }, 6000);
    }
  }

  function bytes(tamanho) {
    if (!tamanho) { return "0 B"; }
    if (tamanho < 1024) { return tamanho + " B"; }
    if (tamanho < 1024 * 1024) { return (tamanho / 1024).toFixed(1) + " KB"; }
    return (tamanho / (1024 * 1024)).toFixed(1) + " MB";
  }

  async function listar(elementoLista, dir, aoAbrirPasta, aoAbrirArquivo, nomeAtivo) {
    const dados = await pedir("/api/arquivos?dir=" + encodeURIComponent(dir));
    elementoLista.textContent = "";
    const acima = document.createElement("button");
    acima.className = "item pasta";
    acima.textContent = "↑ ..";
    acima.addEventListener("click", () => aoAbrirPasta(dados.dir.split("/").filter(Boolean).slice(0, -1).join("/")));
    if (dados.dir) { elementoLista.appendChild(acima); }
    for (const entrada of dados.itens) {
      const botao = document.createElement("button");
      botao.className = "item" + (entrada.pasta ? " pasta" : "") + (entrada.caminho === nomeAtivo ? " ativo" : "");
      botao.textContent = entrada.pasta ? entrada.nome + "/" : entrada.nome;
      botao.title = entrada.pasta ? entrada.caminho : entrada.caminho + " · " + bytes(entrada.tamanho);
      botao.addEventListener("click", () => {
        if (entrada.pasta) { aoAbrirPasta(entrada.caminho); } else { aoAbrirArquivo(entrada.caminho); }
      });
      elementoLista.appendChild(botao);
    }
    return dados;
  }

  return { pedir, enviar, status, bytes, listar };
})();
```


## `www/js/arquivos.js`

```javascript
"use strict";

// Painel reutilizado por Workspace, Backend e Frontend: lista à esquerda,
// editor à direita, Salvar com backup no servidor.
const AtenasPainel = (() => {
  function criar({ dirInicial = "", aoAbrir = null } = {}) {
    const estado = { dir: "", caminho: null };
    const el = {
      lista: document.getElementById("lista"),
      nome: document.getElementById("nome"),
      texto: document.getElementById("texto"),
      salvar: document.getElementById("salvar"),
      status: document.getElementById("status"),
    };

    async function carregarPasta(dir) {
      try {
        const dados = await Atenas.listar(el.lista, dir, carregarPasta, abrir, estado.caminho);
        estado.dir = dados.dir;
        document.getElementById("dir").textContent = "/" + dados.dir;
      } catch (erro) {
        Atenas.status(el.status, "erro: " + erro.message, "erro");
      }
    }

    async function abrir(caminho) {
      try {
        const dados = await Atenas.pedir("/api/arquivo?caminho=" + encodeURIComponent(caminho));
        estado.caminho = dados.caminho;
        el.nome.textContent = dados.caminho;
        el.texto.value = dados.conteudo;
        el.texto.disabled = false;
        el.salvar.disabled = false;
        if (aoAbrir) { aoAbrir(dados); }
        Atenas.status(el.status, Atenas.bytes(dados.tamanho), "ok");
        carregarPasta(estado.dir);
      } catch (erro) {
        Atenas.status(el.status, "erro: " + erro.message, "erro");
      }
    }

    async function salvar() {
      if (!estado.caminho) { return; }
      try {
        const dados = await Atenas.enviar("/api/arquivo", {
          caminho: estado.caminho, conteudo: el.texto.value,
        });
        Atenas.status(el.status, "salvo (" + Atenas.bytes(dados.tamanho) + ")", "ok");
      } catch (erro) {
        Atenas.status(el.status, "erro ao salvar: " + erro.message, "erro");
      }
    }

    el.salvar.addEventListener("click", salvar);
    el.texto.addEventListener("keydown", (evento) => {
      if ((evento.ctrlKey || evento.metaKey) && evento.key === "s") {
        evento.preventDefault();
        salvar();
      }
    });
    carregarPasta(dirInicial);
    return { estado, carregarPasta, abrir, salvar, elementos: el };
  }
  return { criar };
})();
```


## `www/js/backend.js`

```javascript
"use strict";

const painel = AtenasPainel.criar({ dirInicial: "atenaspy" });
const status = document.getElementById("status");

async function carregarLog() {
  try {
    const dados = await Atenas.pedir("/api/log");
    document.getElementById("log").textContent =
      dados.linhas.length ? dados.linhas.join("\n") : "(log vazio)";
  } catch (erro) { Atenas.status(status, "erro no log: " + erro.message, "erro"); }
}

async function limparPyc() {
  try {
    const dados = await Atenas.enviar("/api/limpar-pyc", {});
    Atenas.status(status, "removidos " + dados.removidos + " .pyc", "ok");
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
}

async function reiniciar() {
  try {
    const dados = await Atenas.enviar("/api/reiniciar", { modo: "recreate" });
    Atenas.status(status, "recriando a tela (removidos " + (dados.removidos || 0) + " .pyc)...", "ok");
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
}

// Garantido: o processo morre e, ao abrir de novo, o Python carrega o código
// novo. O recreate acima é rápido, mas pode manter o interpretador antigo.
async function reiniciarProcesso() {
  try {
    const dados = await Atenas.enviar("/api/reiniciar", { modo: "processo" });
    Atenas.status(status, "removidos " + (dados.removidos || 0) + " .pyc — o app vai fechar, abra de novo", "ok");
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
}

document.getElementById("limparPyc").addEventListener("click", limparPyc);
document.getElementById("reiniciar").addEventListener("click", reiniciar);
document.getElementById("reiniciarProcesso").addEventListener("click", reiniciarProcesso);
document.getElementById("atualizarLog").addEventListener("click", carregarLog);
carregarLog();
// F2: o log se atualiza sozinho; o botão continua para forçar.
setInterval(() => { if (!document.hidden) { carregarLog(); } }, 5000);
```


## `www/js/chat.js`

```javascript
"use strict";

const elSessoes = document.getElementById("sessoes");
const elAgentes = document.getElementById("agentes");
const elConversa = document.getElementById("conversa");
const elMensagem = document.getElementById("mensagem");
const elEnviar = document.getElementById("enviar");
const elStatus = document.getElementById("status");
let sessaoAtual = "";
let enviando = false;

function bolha(papel, texto) {
  const caixa = document.createElement("div");
  caixa.className = "msg " + papel;
  const corpo = document.createElement("div");
  corpo.className = "texto";
  corpo.textContent = texto;
  caixa.appendChild(corpo);
  elConversa.appendChild(caixa);
  elConversa.scrollTop = elConversa.scrollHeight;
  return caixa;
}

function nota(rotulo, texto) {
  const caixa = document.createElement("div");
  caixa.className = "msg ferramenta";
  const corpo = document.createElement("div");
  corpo.className = "texto";
  corpo.textContent = rotulo + (texto ? " · " + texto : "");
  caixa.appendChild(corpo);
  elConversa.appendChild(caixa);
  elConversa.scrollTop = elConversa.scrollHeight;
  return caixa;
}

function limparConversa() {
  elConversa.textContent = "";
}

function desenhar(mensagens) {
  limparConversa();
  for (const m of mensagens) {
    if (m.role === "user") { bolha("user", m.content || ""); }
    else if (m.role === "assistant") { bolha("assistant", m.content || "(sem texto)"); }
    else if (m.role === "tool") { nota("ferramenta", String(m.content || "").slice(0, 160)); }
  }
  if (!mensagens.length) {
    const aviso = document.createElement("p");
    aviso.className = "aviso";
    aviso.textContent = "Sem mensagens nesta conversa.";
    elConversa.appendChild(aviso);
  }
}

async function carregarSessoes(selecionar) {
  let lista = await Atenas.pedir("/api/sessoes");
  if (!lista.sessoes.length) {
    const criada = await Atenas.enviar("/api/sessoes", {});
    lista = { sessoes: [criada] };
  }
  elSessoes.textContent = "";
  for (const s of lista.sessoes) {
    const opcao = document.createElement("option");
    opcao.value = s.id;
    opcao.textContent = s.titulo || s.id;
    elSessoes.appendChild(opcao);
  }
  const alvo = selecionar || (lista.sessoes[0] && lista.sessoes[0].id);
  if (alvo) { elSessoes.value = alvo; sessaoAtual = alvo; await abrirSessao(alvo); }
  return lista.sessoes;
}

async function abrirSessao(id) {
  sessaoAtual = id;
  try {
    const dados = await Atenas.pedir("/api/sessao?id=" + encodeURIComponent(id));
    desenhar(dados.mensagens);
  } catch (erro) {
    Atenas.status(elStatus, erro.message, "erro");
  }
}

async function nova() {
  try {
    const dados = await Atenas.enviar("/api/sessoes", {});
    sessaoAtual = dados.id;
    await carregarSessoes(dados.id);
    elMensagem.focus();
  } catch (erro) { Atenas.status(elStatus, erro.message, "erro"); }
}

function lerEventos(bloco, aoEvento) {
  for (const linha of bloco.split("\n")) {
    if (!linha.startsWith("data: ")) { continue; }
    try { aoEvento(JSON.parse(linha.slice(6))); } catch (e) { /* ignora */ }
  }
}

async function enviar() {
  const texto = elMensagem.value.trim();
  if (!texto || enviando) { return; }
  if (!sessaoAtual) { await nova(); }
  enviando = true;
  elEnviar.disabled = true;
  elMensagem.value = "";
  bolha("user", texto);
  const resposta = bolha("assistant", "");
  const corpo = resposta.querySelector(".texto");
  let acumulado = "";
  let erroRecebido = "";

  try {
    const pedido = await fetch("/api/chat", {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mensagem: texto, sessao: sessaoAtual,
                             agente: elAgentes.value || "" }),
    });
    if (!pedido.ok) { throw new Error("HTTP " + pedido.status); }
    const leitor = pedido.body.getReader();
    const decodificador = new TextDecoder();
    let restante = "";
    while (true) {
      const { value, done } = await leitor.read();
      if (done) { break; }
      restante += decodificador.decode(value, { stream: true });
      const blocos = restante.split("\n\n");
      restante = blocos.pop();
      for (const bloco of blocos) {
        lerEventos(bloco, (evento) => {
          if (evento.tipo === "delta") {
            acumulado += evento.texto;
            corpo.textContent = acumulado;
            elConversa.scrollTop = elConversa.scrollHeight;
          } else if (evento.tipo === "chamada") {
            nota("chamando " + evento.nome, evento.argumentos);
          } else if (evento.tipo === "resultado") {
            nota("resultado de " + evento.nome, evento.resultado);
          } else if (evento.tipo === "erro") {
            erroRecebido = evento.mensagem;
            Atenas.status(elStatus, evento.mensagem, "erro");
            nota("erro do provedor", evento.mensagem);
          }
        });
      }
    }
    if (erroRecebido) {
      corpo.textContent = "erro: " + erroRecebido;
      resposta.className = "msg assistente erro";
    } else if (!acumulado) {
      corpo.textContent = "(o provedor respondeu sem texto)";
    }
    Atenas.status(elStatus, "pronto", "ok");
  } catch (erro) {
    Atenas.status(elStatus, erro.message, "erro");
    corpo.textContent = acumulado || "(falhou)";
  } finally {
    enviando = false;
    elEnviar.disabled = false;
    elMensagem.focus();
  }
}

document.getElementById("nova").addEventListener("click", nova);
document.getElementById("limpar").addEventListener("click", async () => {
  try { await Atenas.enviar("/api/sessao", { id: sessaoAtual, acao: "limpar" }); await abrirSessao(sessaoAtual); }
  catch (erro) { Atenas.status(elStatus, erro.message, "erro"); }
});
document.getElementById("apagar").addEventListener("click", async () => {
  try { await Atenas.enviar("/api/sessao/apagar", { id: sessaoAtual }); await carregarSessoes(); }
  catch (erro) { Atenas.status(elStatus, erro.message, "erro"); }
});
elSessoes.addEventListener("change", () => abrirSessao(elSessoes.value));
elEnviar.addEventListener("click", enviar);
elMensagem.addEventListener("keydown", (evento) => {
  if (evento.key === "Enter" && !evento.shiftKey) { evento.preventDefault(); enviar(); }
});

async function carregarAgentesLista() {
  try {
    const dados = await Atenas.pedir("/api/agentes");
    elAgentes.textContent = "";
    const semAgente = document.createElement("option");
    semAgente.value = "";
    semAgente.textContent = "sem agente";
    elAgentes.appendChild(semAgente);
    for (const agente of dados.agentes || []) {
      const opcao = document.createElement("option");
      opcao.value = agente.id;
      opcao.textContent = agente.nome;
      elAgentes.appendChild(opcao);
    }
  } catch (erro) { Atenas.status(elStatus, erro.message, "erro"); }
}

carregarAgentesLista().then(carregarSessoes)
  .catch((erro) => Atenas.status(elStatus, erro.message, "erro"));
```


## `www/js/config.js`

```javascript
"use strict";

// Tela de Configurações com as duas abas do UruChat (sem Vozes).
// Toda validação de verdade fica no backend; aqui só se mostra o erro dele.

const q = (id) => document.getElementById(id);
let provedores = [];
let editandoProv = "";
let listaAgentes = [];
let editandoAg = "";
let listaProjetos = [];

function aviso(elemento, texto, erro) {
  elemento.textContent = texto || "";
  elemento.className = "status";
  elemento.style.color = erro ? "var(--erro)" : "var(--ok)";
}

/* ---------------- abas ---------------- */

document.querySelectorAll(".cfg-aba").forEach((botao) => {
  botao.addEventListener("click", () => {
    document.querySelectorAll(".cfg-aba").forEach((outro) => {
      outro.classList.toggle("ativo", outro === botao);
    });
    const alvo = botao.dataset.aba;
    q("painel-provedores").hidden = alvo !== "provedores";
    q("painel-agentes").hidden = alvo !== "agentes";
    if (alvo === "agentes") { carregarAgentes(); }
  });
});

/* ---------------- provedores ---------------- */

function modeloDe(provedor) {
  return provedor.modelos || [];
}

function renderProvedores() {
  const caixa = q("provItens");
  caixa.textContent = "";
  if (!provedores.length) {
    const vazio = document.createElement("div");
    vazio.className = "cfg-vazio";
    vazio.textContent = "Nenhum provedor ainda.";
    caixa.appendChild(vazio);
    return;
  }
  for (const provedor of provedores) {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "cfg-prov" + (provedor.id === editandoProv ? " ativo" : "");
    const nome = document.createElement("span");
    nome.className = "cfg-prov-nome";
    nome.textContent = provedor.nome;
    const info = document.createElement("span");
    info.className = "cfg-prov-info";
    const quantidade = modeloDe(provedor).length;
    info.textContent = (provedor.tipo === "anthropic" ? "Anthropic" : "Compatível com OpenAI")
      + " · " + quantidade + (quantidade === 1 ? " modelo" : " modelos")
      + (provedor.tem_chave ? "" : " · sem chave");
    botao.append(nome, info);
    botao.addEventListener("click", () => editarProvedor(provedor.id));
    caixa.appendChild(botao);
  }
}

function ajustarTipo() {
  const anthropic = q("pTipo").value === "anthropic";
  q("linPensamento").querySelector("label") || null;
  q("linPensamento").firstChild.textContent = anthropic ? "Mostrar raciocínio (Claude)" : "Raciocínio";
  q("pPensamento").options[0].text = anthropic ? "Mostrar" : "Ligado";
  q("pPensamento").options[1].text = anthropic ? "Esconder" : "Desligado";
  q("linFormato").hidden = anthropic;
  q("linTemperatura").hidden = anthropic;
  q("pUrl").placeholder = anthropic
    ? "Vazio usa o padrão da Anthropic"
    : "Endereço base da API";
}

function editarProvedor(ident) {
  editandoProv = ident;
  const provedor = provedores.find((p) => p.id === ident) || null;
  q("pNome").value = provedor ? provedor.nome : "";
  q("pTipo").value = provedor ? provedor.tipo : "openai";
  q("pUrl").value = provedor ? provedor.url || "" : "";
  q("pChave").value = "";
  q("pChave").placeholder = provedor && provedor.tem_chave ? "Chave guardada" : "Cole a chave da API";
  q("pModelos").value = provedor ? modeloDe(provedor).join("\n") : "";
  q("pMaxTokens").value = provedor ? provedor.max_tokens : 8192;
  q("pContexto").value = provedor ? provedor.contexto : 128000;
  q("pPensamento").value = provedor && provedor.pensamento === false ? "0" : "1";
  q("pFormato").value = provedor && provedor.formato_pensamento ? provedor.formato_pensamento : "nenhum";
  q("pTemperatura").value =
    provedor && provedor.temperatura !== null && provedor.temperatura !== undefined
      ? provedor.temperatura : "";
  q("pStream").value = provedor && provedor.stream === true ? "1"
    : (provedor && provedor.stream === false ? "0" : "");
  q("pRemover").hidden = !provedor;
  q("provCampos").hidden = false;
  q("provVazio").hidden = true;
  ajustarTipo();
  aviso(q("pStatus"), "");
  renderProvedores();
}

async function carregarProvedores() {
  try {
    const dados = await Atenas.pedir("/api/provedores");
    provedores = dados.provedores || [];
    if (editandoProv && !provedores.some((p) => p.id === editandoProv)) { editandoProv = ""; }
    renderProvedores();
    if (editandoProv) { editarProvedor(editandoProv); }
    else if (provedores.length) { editarProvedor(provedores[0].id); }
    return dados;
  } catch (erro) {
    aviso(q("pStatus"), erro.message, true);
    return { provedores: [] };
  }
}

async function salvarProvedor() {
  const corpo = {
    acao: "salvar",
    id: editandoProv || "",
    nome: q("pNome").value,
    tipo: q("pTipo").value,
    url: q("pUrl").value,
    modelos: q("pModelos").value,
    max_tokens: q("pMaxTokens").value,
    contexto: q("pContexto").value,
    pensamento: q("pPensamento").value === "1",
    formato_pensamento: q("pFormato").value,
    temperatura: q("pTemperatura").value,
    stream: q("pStream").value === "" ? null : q("pStream").value === "1",
  };
  const chave = q("pChave").value.trim();
  if (chave) { corpo.chave = chave; }
  aviso(q("pStatus"), "salvando…");
  try {
    const dados = await Atenas.enviar("/api/provedores", corpo);
    provedores = dados.provedores || [];
    if (!editandoProv) {
      const achado = provedores.filter((p) => p.nome === corpo.nome.trim());
      editandoProv = achado.length ? achado[achado.length - 1].id : "";
    }
    if (editandoProv) { editarProvedor(editandoProv); }
    aviso(q("pStatus"), "salvo");
    renderProvedores();
  } catch (erro) {
    aviso(q("pStatus"), erro.message, true);
  }
}

async function removerProvedor() {
  const provedor = provedores.find((p) => p.id === editandoProv);
  if (!provedor) { return; }
  try {
    const dados = await Atenas.enviar("/api/provedores", { acao: "remover", id: provedor.id });
    provedores = dados.provedores || [];
    editandoProv = "";
    q("provCampos").hidden = true;
    q("provVazio").hidden = false;
    renderProvedores();
    aviso(q("pStatus"), "");
  } catch (erro) {
    aviso(q("pStatus"), erro.message, true);
  }
}

async function descobrirModelos() {
  if (!editandoProv) {
    aviso(q("pStatus"), "salve o provedor antes de descobrir modelos", true);
    return;
  }
  aviso(q("pStatus"), "consultando o provedor…");
  try {
    const dados = await Atenas.enviar("/api/provedores/descobrir", { id: editandoProv });
    if (!dados.ok) { aviso(q("pStatus"), dados.mensagem, true); return; }
    q("pModelos").value = dados.modelos.join("\n");
    aviso(q("pStatus"), dados.modelos.length + " modelos — clique em Salvar");
  } catch (erro) {
    aviso(q("pStatus"), erro.message, true);
  }
}

q("pTipo").addEventListener("change", ajustarTipo);
q("provNovo").addEventListener("click", () => { editarProvedor(""); q("pNome").focus(); });
q("pSalvar").addEventListener("click", salvarProvedor);
q("pRemover").addEventListener("click", removerProvedor);
q("pDescobrir").addEventListener("click", descobrirModelos);

/* ---------------- agentes ---------------- */

function renderModelos() {
  const select = q("aModelo");
  select.textContent = "";
  const itens = [];
  for (const provedor of provedores) {
    for (const modelo of modeloDe(provedor)) {
      itens.push({ valor: provedor.id + "/" + modelo, rotulo: provedor.nome + " · " + modelo });
    }
  }
  if (!itens.length) {
    const vazia = document.createElement("option");
    vazia.value = "";
    vazia.textContent = "Nenhum modelo — salve um provedor com modelos";
    select.appendChild(vazia);
    return;
  }
  for (const item of itens) {
    const opcao = document.createElement("option");
    opcao.value = item.valor;
    opcao.textContent = item.rotulo;
    select.appendChild(opcao);
  }
}

function renderProjetos(marcados) {
  const caixa = q("aProjetos");
  caixa.textContent = "";
  if (!listaProjetos.length) {
    const dica = document.createElement("span");
    dica.className = "cfg-dica";
    dica.textContent = "Nenhum projeto no Workspace (crie uma pasta em workspace/).";
    caixa.appendChild(dica);
    return;
  }
  for (const nome of listaProjetos) {
    const rotulo = document.createElement("label");
    const caixa_ = document.createElement("input");
    caixa_.type = "checkbox";
    caixa_.value = nome;
    caixa_.checked = marcados.indexOf(nome) >= 0;
    const texto = document.createElement("span");
    texto.textContent = nome === "raiz" ? "raiz (todo o app)" : nome;
    rotulo.append(caixa_, texto);
    caixa.appendChild(rotulo);
  }
}

function renderAgentes() {
  const caixa = q("agItens");
  caixa.textContent = "";
  if (!listaAgentes.length) {
    const vazio = document.createElement("div");
    vazio.className = "cfg-vazio";
    vazio.textContent = "Nenhum agente ainda.";
    caixa.appendChild(vazio);
    return;
  }
  for (const agente of listaAgentes) {
    const botao = document.createElement("button");
    botao.type = "button";
    botao.className = "cfg-prov" + (agente.id === editandoAg ? " ativo" : "");
    const nome = document.createElement("span");
    nome.className = "cfg-prov-nome";
    nome.textContent = agente.nome;
    const info = document.createElement("span");
    info.className = "cfg-prov-info";
    const quantidade = (agente.projetos || []).length;
    info.textContent = "Modo " + agente.modo + " · " + quantidade +
      (quantidade === 1 ? " projeto" : " projetos");
    botao.append(nome, info);
    botao.addEventListener("click", () => editarAgente(agente.id));
    caixa.appendChild(botao);
  }
}

function contarIdentidade() {
  q("aContagem").textContent = q("aIdentidade").value.length + " caracteres";
}

function editarAgente(ident) {
  editandoAg = ident;
  const agente = listaAgentes.find((a) => a.id === ident) || null;
  renderModelos();
  q("aNome").value = agente ? agente.nome : "";
  q("aIdentidade").value = agente ? agente.identidade || "" : "";
  if (agente && agente.modelo) { q("aModelo").value = agente.modelo; }
  q("aModo").value = agente ? agente.modo : "minimo";
  renderProjetos(agente ? agente.projetos || [] : []);
  q("aRemover").hidden = !agente;
  q("agCampos").hidden = false;
  q("agVazio").hidden = true;
  contarIdentidade();
  aviso(q("aStatus"), "");
  renderAgentes();
}

async function carregarAgentes() {
  try {
    const [dados, projetos] = await Promise.all([
      Atenas.pedir("/api/agentes"),
      Atenas.pedir("/api/ws/projetos"),
    ]);
    listaAgentes = dados.agentes || [];
    listaProjetos = projetos.projetos || [];
    renderModelos();
    if (editandoAg && !listaAgentes.some((a) => a.id === editandoAg)) { editandoAg = ""; }
    renderAgentes();
    if (editandoAg) { editarAgente(editandoAg); }
    else if (listaAgentes.length) { editarAgente(listaAgentes[0].id); }
    else { q("agVazio").hidden = false; q("agCampos").hidden = true; }
  } catch (erro) {
    aviso(q("aStatus"), erro.message, true);
  }
}

async function salvarAgente() {
  const marcados = [];
  q("aProjetos").querySelectorAll("input").forEach((caixa) => {
    if (caixa.checked) { marcados.push(caixa.value); }
  });
  const corpo = {
    id: editandoAg || "",
    nome: q("aNome").value,
    identidade: q("aIdentidade").value,
    modelo: q("aModelo").value,
    modo: q("aModo").value,
    projetos: marcados,
  };
  aviso(q("aStatus"), "salvando…");
  try {
    const dados = await Atenas.enviar("/api/agentes/salvar", corpo);
    editandoAg = dados.agente.id;
    await carregarAgentes();
    editarAgente(editandoAg);
    aviso(q("aStatus"), "salvo");
  } catch (erro) {
    aviso(q("aStatus"), erro.message, true);
  }
}

async function removerAgente() {
  const agente = listaAgentes.find((a) => a.id === editandoAg);
  if (!agente) { return; }
  try {
    await Atenas.enviar("/api/agentes/apagar", { id: agente.id });
    editandoAg = "";
    q("agCampos").hidden = true;
    q("agVazio").hidden = false;
    await carregarAgentes();
    aviso(q("aStatus"), "");
  } catch (erro) {
    aviso(q("aStatus"), erro.message, true);
  }
}

q("agNovo").addEventListener("click", () => { editarAgente(""); q("aNome").focus(); });
q("aSalvar").addEventListener("click", salvarAgente);
q("aRemover").addEventListener("click", removerAgente);
q("aIdentidade").addEventListener("input", contarIdentidade);

/* ---------------- início ---------------- */

(async () => {
  await carregarProvedores();
  await carregarAgentes();
})();


/* ---------------- teste real do provedor ---------------- */

function mostrarTeste(dados) {
  const caixa = q("pTeste");
  caixa.style.display = "block";
  caixa.textContent = "";
  const linhas = [];
  for (const etapa of dados.etapas || []) {
    linhas.push((etapa.ok ? "✓ " : "✗ ") + etapa.etapa + " — " + etapa.detalhe);
  }
  if (dados.sugestao) { linhas.push("\n→ " + dados.sugestao); }
  caixa.textContent = linhas.join("\n");
  caixa.style.color = dados.ok ? "var(--ok)" : "var(--erro)";
}

async function testarProvedor() {
  if (!editandoProv) {
    aviso(q("pStatus"), "salve o provedor antes de testar", true);
    return;
  }
  aviso(q("pStatus"), "testando…");
  q("pTeste").style.display = "none";
  try {
    const dados = await Atenas.enviar("/api/provedores/testar", {
      id: editandoProv, modelo: "",
    });
    mostrarTeste(dados);
    aviso(q("pStatus"), dados.ok ? "teste ok" : "o teste falhou — veja o detalhe", !dados.ok);
  } catch (erro) {
    const caixa = q("pTeste");
    caixa.style.display = "block";
    caixa.style.color = "var(--erro)";
    caixa.textContent = "✗ " + erro.message;
    aviso(q("pStatus"), "erro", true);
  }
}

q("pTestar").addEventListener("click", testarProvedor);
```


## `www/js/frontend.js`

```javascript
"use strict";

const painel = AtenasPainel.criar({
  dirInicial: "www",
  aoAbrir: (dados) => { document.getElementById("abrir").disabled = !dados.caminho; },
});
const status = document.getElementById("status");

document.getElementById("abrir").addEventListener("click", () => {
  if (!painel.estado.caminho) { return; }
  location.href = "/" + painel.estado.caminho.replace(/^www\//, "");
});
document.getElementById("recarregar").addEventListener("click", () => location.reload());
```


## `www/js/inicio.js`

```javascript
"use strict";

const elDados = document.getElementById("dados");
const elStatus = document.getElementById("status");

function linha(rotulo, valor) {
  const div = document.createElement("div");
  const forte = document.createElement("b");
  forte.textContent = valor;
  div.append(rotulo, forte);
  return div;
}

async function carregar() {
  try {
    const [sistema, ping] = await Promise.all([
      Atenas.pedir("/api/sistema"),
      Atenas.pedir("/api/ping"),
    ]);
    elDados.textContent = "";
    elDados.append(
      linha("versão", sistema.versao),
      linha("modo", sistema.modo),
      linha("python", sistema.python),
      linha("porta", String(ping.porta)),
      linha("arquitetura", sistema.arch),
      linha("uptime", sistema.uptime_s + " s"),
      linha("disco livre", sistema.livre_mb + " MB"),
    );
    Atenas.status(elStatus, "vivo", "ok");
  } catch (erro) {
    elDados.textContent = "não consegui ler o estado: " + erro.message;
    Atenas.status(elStatus, "erro", "erro");
  }
}

carregar();
setInterval(carregar, 30000);
```


## `www/js/navegador.js`

```javascript
"use strict";

const status = document.getElementById("status");
const quadro = document.getElementById("quadro");

document.getElementById("abrirInterno").addEventListener("click", () => {
  const caminho = (document.getElementById("interno").value || "/").trim();
  quadro.src = caminho.startsWith("/") ? caminho : "/" + caminho;
  Atenas.status(status, "abrindo " + quadro.src, "ok");
});

document.getElementById("abrirExterno").addEventListener("click", async () => {
  const url = (document.getElementById("externo").value || "").trim();
  if (!url) { Atenas.status(status, "informe a url", "erro"); return; }
  try {
    await Atenas.enviar("/api/navegar", { url });
    Atenas.status(status, "pedido enviado à WebView do app", "ok");
  } catch (erro) {
    Atenas.status(status, erro.message, "erro");
  }
});

quadro.addEventListener("load", () => Atenas.status(status, "carregado", "ok"));
```


## `www/js/terminal.js`

```javascript
"use strict";

const elCmd = document.getElementById("cmd");
const elSaida = document.getElementById("saida");
const elStatus = document.getElementById("status");
const historico = [];
let posicao = 0;
let ocupado = false;

function escrever(texto) {
  elSaida.textContent += texto;
  elSaida.scrollTop = elSaida.scrollHeight;
}

async function executar() {
  const cmd = elCmd.value.trim();
  if (!cmd || ocupado) { return; }
  ocupado = true;
  document.getElementById("executar").disabled = true;
  historico.push(cmd);
  posicao = historico.length;
  escrever("\n$ " + cmd + "\n");
  elCmd.value = "";
  try {
    const dados = await Atenas.enviar("/api/exec", { cmd, prazo: 30 });
    escrever(dados.saida || "");
    if (dados.estourou) {
      escrever("[estourou o prazo]\n");
      Atenas.status(elStatus, "prazo esgotado", "erro");
    } else {
      Atenas.status(elStatus, "código " + dados.codigo + " · " + dados.segundos + "s",
        dados.codigo === 0 ? "ok" : "erro");
    }
  } catch (erro) {
    escrever("[erro] " + erro.message + "\n");
    Atenas.status(elStatus, "erro", "erro");
  } finally {
    ocupado = false;
    document.getElementById("executar").disabled = false;
    elCmd.focus();
  }
}

document.getElementById("executar").addEventListener("click", executar);
document.getElementById("limpar").addEventListener("click", () => { elSaida.textContent = ""; });
elCmd.addEventListener("keydown", (evento) => {
  if (evento.key === "Enter") { executar(); return; }
  if (evento.key === "ArrowUp" && posicao > 0) {
    evento.preventDefault();
    posicao -= 1;
    elCmd.value = historico[posicao];
  }
  if (evento.key === "ArrowDown") {
    evento.preventDefault();
    posicao = Math.min(historico.length, posicao + 1);
    elCmd.value = historico[posicao] || "";
  }
});
elCmd.focus();
```


## `www/js/workspace.js`

```javascript
"use strict";

const painel = AtenasPainel.criar({ dirInicial: "" });
const status = document.getElementById("status");
const elNovo = document.getElementById("novoNome");

function nomeValido() {
  const nome = (elNovo.value || "").trim();
  if (!nome) { Atenas.status(status, "informe um nome", "erro"); return ""; }
  return nome;
}

async function criarArquivo() {
  const nome = nomeValido();
  if (!nome) { return; }
  const caminho = (painel.estado.dir ? painel.estado.dir + "/" : "") + nome;
  try {
    await Atenas.enviar("/api/arquivo", { caminho, conteudo: "" });
    elNovo.value = "";
    Atenas.status(status, "criado: " + caminho, "ok");
    painel.abrir(caminho);
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
}

async function criarPasta() {
  const nome = nomeValido();
  if (!nome) { return; }
  const caminho = (painel.estado.dir ? painel.estado.dir + "/" : "") + nome;
  try {
    await Atenas.enviar("/api/pasta", { caminho });
    elNovo.value = "";
    Atenas.status(status, "pasta criada: " + caminho, "ok");
    painel.carregarPasta(painel.estado.dir);
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
}

async function renomear() {
  const nome = nomeValido();
  if (!nome || !painel.estado.caminho) { return; }
  const base = painel.estado.caminho.split("/").slice(0, -1).join("/");
  const destino = (base ? base + "/" : "") + nome;
  try {
    await Atenas.enviar("/api/renomear", { de: painel.estado.caminho, para: destino });
    elNovo.value = "";
    Atenas.status(status, "renomeado para: " + destino, "ok");
    painel.carregarPasta(painel.estado.dir);
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
}

async function apagar() {
  if (!painel.estado.caminho) { return; }
  try {
    await Atenas.enviar("/api/apagar", { caminho: painel.estado.caminho, recursivo: false });
    Atenas.status(status, "apagado: " + painel.estado.caminho, "ok");
    painel.estado.caminho = null;
    document.getElementById("nome").textContent = "nenhum arquivo";
    document.getElementById("texto").value = "";
    document.getElementById("salvar").disabled = true;
    painel.carregarPasta(painel.estado.dir);
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
}

async function baixar() {
  if (!painel.estado.caminho) { return; }
  try {
    const resposta = await Atenas.pedir("/api/baixar?caminho=" + encodeURIComponent(painel.estado.caminho));
    const blob = await resposta.blob();
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = painel.estado.caminho.split("/").pop();
    link.click();
    URL.revokeObjectURL(link.href);
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
}

async function enviarArquivo(arquivo) {
  if (!arquivo) { return; }
  const leitor = new FileReader();
  leitor.onload = async () => {
    const base64 = String(leitor.result).split(",", 2)[1] || "";
    const caminho = (painel.estado.dir ? painel.estado.dir + "/" : "") + arquivo.name;
    try {
      const dados = await Atenas.enviar("/api/enviar", { caminho, conteudo_base64: base64 });
      Atenas.status(status, "enviado: " + dados.caminho + " (" + Atenas.bytes(dados.tamanho) + ")", "ok");
      painel.carregarPasta(painel.estado.dir);
    } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
  };
  leitor.readAsDataURL(arquivo);
}

document.getElementById("criarArquivo").addEventListener("click", criarArquivo);
document.getElementById("criarPasta").addEventListener("click", criarPasta);
document.getElementById("renomear").addEventListener("click", renomear);
document.getElementById("apagar").addEventListener("click", apagar);
document.getElementById("baixar").addEventListener("click", baixar);
document.getElementById("arquivo").addEventListener("change", (evento) => enviarArquivo(evento.target.files[0]));


// F2: envio por base64 — independe do seletor de arquivos da WebView,
// que o bootstrap `webview` do p4a pode não implementar.
async function enviarBase64() {
  const nome = (document.getElementById("novoNome").value || "").trim();
  const dados = (document.getElementById("base64").value || "").trim();
  if (!nome || !dados) { Atenas.status(status, "informe nome e base64", "erro"); return; }
  const caminho = (painel.estado.dir ? painel.estado.dir + "/" : "") + nome;
  try {
    const resposta = await Atenas.enviar("/api/enviar", { caminho, conteudo_base64: dados });
    document.getElementById("base64").value = "";
    Atenas.status(status, "enviado: " + resposta.caminho + " (" + Atenas.bytes(resposta.tamanho) + ")", "ok");
    painel.carregarPasta(painel.estado.dir);
  } catch (erro) { Atenas.status(status, "erro: " + erro.message, "erro"); }
}

document.getElementById("enviarBase64").addEventListener("click", enviarBase64);
```


---

# 6. Build e CI

## `buildozer.spec`

```ini
[app]

# Nome e identificador do app.
title = Atenas
package.name = atenas
package.domain = com.atenas

# Código-fonte: a raiz do repositório.
source.dir = .
# Todo o projeto vai para o APK (a arvore do app e a arvore real).
source.include_exts = py,html,css,js,json,svg,png,webmanifest,md,txt,spec,yml,yaml,sh,ini,cfg
# arquivos sem extensao (o filtro acima nao os pega)
source.include_patterns = .gitignore
# estado e artefatos de build ficam de fora
source.exclude_dirs = .git,.buildozer,bin,dados,workspace,__pycache__

version = 0.1.0
android.numeric_version = 1

# F0 não precisa de nada além da stdlib.
requirements = python3
p4a.bootstrap = webview
p4a.branch = develop
# Porta que o bootstrap `webview` do p4a usa e que o servidor precisa
# escutar. O default do p4a é 5000: sem esta linha a WebView nunca acha
# o servidor do Atenas (que sobe em 5002).
p4a.port = 5002

# Rotação livre. O p4a só aceita portrait/landscape/*-reverse; o buildozer
# expande "all" nas quatro e o manifest fica "unspecified", então o app gira.
orientation = all
fullscreen = 0

# arm64-v8a cobre praticamente qualquer tablet/celular atual; armv7 entra
# depois, quando o F0 estiver provado.
android.archs = arm64-v8a
android.api = 34
android.minapi = 24
android.ndk_api = 24
android.accept_sdk_license = True

# NÃO existe chave para fixar build-tools no buildozer 1.6.0: ele sempre pega
# a "última" da lista e, com a 38.0.0-rc1, monta um nome inválido. Quem trata
# isso é tools/corrige_buildozer.py, rodado antes do build no CI.

# O servidor é local: só a INTERNET (para as APIs dos provedores, no F2).
android.permissions = INTERNET

# Deixar o app ser copiado/backup pelo sistema não é necessário no F0.
android.allow_backup = False

[buildozer]
log_level = 2
warn_on_root = 1
```


## `.github/workflows/apk.yml`

```yaml
name: APK

on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  apk:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: "17"

      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Dependências do sistema
        run: |
          sudo apt-get update

          # libltdl-dev fornece a macro LT_SYS_SYMBOL_USCORE, exigida pelo
          # recipe libffi do python-for-android (sem ela o autoreconf falha
          # e o build morre em hostpython3 com exit 1).
          sudo apt-get install -y \
            autoconf automake libtool libltdl-dev pkg-config zip unzip \
            zlib1g-dev libncurses5-dev libncursesw5-dev \
            cmake libffi-dev libssl-dev

      - name: Buildozer
        run: |
          python -m pip install --upgrade pip wheel setuptools
          python -m pip install "cython<3" buildozer

      # Sem isto o buildozer 1.6.0 pede "build-tools;38.0.0rc1" (nome que o
      # sdkmanager não reconhece) e o job morre em "Aidl not found".
      - name: Corrige bug do buildozer (build-tools rc)
        run: python tools/corrige_buildozer.py

      - name: Cache do buildozer
        uses: actions/cache@v4
        with:
          path: |
            ~/.buildozer
            .buildozer
          key: buildozer-${{ runner.os }}-${{ hashFiles('buildozer.spec') }}
          restore-keys: |
            buildozer-${{ runner.os }}-

      - name: Build (debug)
        run: buildozer -v android debug

      - uses: actions/upload-artifact@v4
        with:
          name: atenas-apk
          path: bin/*.apk
          if-no-files-found: error
```


## `tools/corrige_buildozer.py`

```python
#!/usr/bin/env python3
"""Contorna um bug do buildozer 1.6.0, só no CI.

O `sdkmanager` lista `build-tools;38.0.0-rc1`; o buildozer converte o nome com
`packaging.version.parse` e, ao remontar a string, perde o hífen: pede
`build-tools;38.0.0rc1`, que o próprio sdkmanager não reconhece. Resultado:
nada é instalado, a pasta build-tools fica vazia e o job morre em
"Aidl not found" (exit 1), antes de qualquer código do Atenas rodar.

A correção é local e reversível: ignorar versões com letras (rc, beta, alpha)
ao montar a lista de candidatas, e o buildozer passa a pegar a última estável.

Uso:
    python tools/corrige_buildozer.py                 # buildozer instalado
    python tools/corrige_buildozer.py --arquivo F    # testa um arquivo qualquer
"""

import argparse
import importlib.util
import os
import sys

ANCORA = "            build_tools_versions.append(parse(version))"
GUARDA = (
    "            if any(c.isalpha() for c in version):\n"
    "                continue\n"
)


def caminho_padrao():
    """android.py do buildozer instalado, ou None se ele não estiver presente."""
    if importlib.util.find_spec("buildozer") is None:
        return None
    import buildozer
    return os.path.join(os.path.dirname(buildozer.__file__), "targets", "android.py")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Corrige o bug de build-tools rc do buildozer.")
    ap.add_argument("--arquivo", help="android.py alternativo (para testar o patch)")
    args = ap.parse_args(argv)

    caminho = args.arquivo or caminho_padrao()
    if not caminho:
        print("buildozer não instalado: nada a corrigir.", file=sys.stderr)
        return 1

    with open(caminho, encoding="utf-8") as f:
        fonte = f.read()
    if GUARDA in fonte:
        print("já corrigido:", caminho)
        return 0
    if ANCORA not in fonte:
        print("ponto de ancoragem não encontrado em", caminho, file=sys.stderr)
        return 1

    with open(caminho, "w", encoding="utf-8") as f:
        f.write(fonte.replace(ANCORA, GUARDA + ANCORA, 1))
    print("corrigido:", caminho)
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

