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
    return texto[:LIMITE_SAIDA] + f"\n[... saida truncada em {LIMITE_SAIDA} bytes]"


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
            check=False,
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
        # O buffer do filho herdou os objetos sys.stdout/stderr do pai, que
        # apontam para o destino ANTIGO (log, arquivo de teste): sem recriá-los
        # o print do filho se perde e o pipe chega vazio. Reidrata os dois em
        # cima dos descritores 1 e 2, já redirecionados para o pipe.
        sys.stdout = os.fdopen(1, "w", buffering=1, encoding="utf-8", errors="replace")
        sys.stderr = os.fdopen(2, "w", buffering=1, encoding="utf-8", errors="replace")
        sys.stdin = open(os.devnull, encoding="utf-8")  # noqa: SIM115 - vida curta: o filho morre em os._exit

        try:
            resource.setrlimit(resource.RLIMIT_CPU, (prazo, prazo + 1))
        except (ValueError, OSError):
            pass

        try:
            exec(compile(codigo, "<atenas>", "exec"), {"__name__": "__atenas__"})  # noqa: S102 - exec e o nucleo do harness
        except SystemExit as saida:
            falhou = bool(getattr(saida, "code", 0))
        except BaseException:  # noqa: BLE001 - borda do sistema: falha isolada nao deve derrubar o processo
            traceback.print_exc()
            falhou = True

        try:
            sys.stdout.flush()
            sys.stderr.flush()
        except (ValueError, OSError):
            pass
    except BaseException:  # noqa: BLE001 - borda do sistema: falha isolada nao deve derrubar o processo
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
        saida += f"\n[... saida truncada em {LIMITE_SAIDA} bytes]"
    return {
        "codigo": codigo_fim,
        "saida": saida,
        "estourou": estourou,
        "segundos": round(time.time() - inicio, 2),
    }
