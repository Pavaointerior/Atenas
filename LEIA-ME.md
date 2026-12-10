# Atenas

Harness de bolso que roda **dentro do próprio APK**: Python embutido servindo
`127.0.0.1:5002` e uma WebView apontando para lá. Sem Termux, sem servidor
externo, sem conta de ninguém.

Estado: **F1** — esqueleto utilizável: terminal, arquivos, sistema, provedor.

## Abrir

- **APK**: instalar e abrir. A WebView já recebe a URL com token (`/?t=...`) e o
  cookie `HttpOnly`; nenhuma rota fica aberta.
- **Termux**: `python main.py` — a URL impressa leva o token.

## Telas (um toque no launcher)

| Tela | O que faz |
|---|---|
| Terminal | roda comandos shell (`/api/exec`) |
| Navegador | abre caminhos internos; URL externa vai pela WebView |
| Workspace | navega/edita/cria/renomeia/apaga/baixa/envia em toda a raiz |
| Backend | `atenaspy/`, log do servidor, limpar `.pyc`, reiniciar o app |
| Frontend | só `www/`, com Abrir e Recarregar |
| Chat | área do agente (F3) — ainda sem conversa |
| API | cadastra provedor OpenAI-compatível, testa `/models` |

## Rotas

Todas exigem token (query `?t=`, header `X-Atenas-Token` ou cookie).

```
GET  /api/ping · /api/sistema · /api/log
GET  /api/arquivos?dir= · /api/arquivo?caminho= · /api/backups?caminho=
GET  /api/baixar?caminho= · /api/config · /api/config/modelos
POST /api/arquivo · /api/pasta · /api/renomear · /api/apagar · /api/enviar
POST /api/restaurar · /api/exec · /api/python
POST /api/reiniciar · /api/limpar-pyc · /api/navegar
POST /api/config · /api/config/ativo · /api/config/remover · /api/config/testar
```

## Estrutura

```
main.py               entrada única (Termux | APK) + WebView com token
atenaspy/
  ferramentas.py      fachada: o que a interface e o agente usam
  nucleo/
    caminhos.py       raiz/www/dados/workspace/backups + resolução segura
    seguranca.py      token (comparação em tempo constante)
    runtime.py        shell (subprocesso) e Python (fork + SIGKILL)
    backup.py         20 cópias por arquivo antes de gravar
    config.py         provedores (dados/config.json) e chaves (dados/segredos.json 600)
    provedor.py       /models do provedor OpenAI-compatível
  rotas/
    estatico.py       HTTP, token, despacho, www/
    arquivos.py       CRUD + baixar/enviar + backups
    terminal.py       /api/exec e /api/python
    sistema.py        estado, log, reiniciar, limpar .pyc, navegar
    config.py         provedores
www/                  launcher + 7 telas (sem CDN, sem build)
buildozer.spec        p4a webview, p4a.port = 5002, arm64-v8a
tests/                unittest (roda no Termux, sem APK)
```

## Segurança

- Token obrigatório em toda rota; `127.0.0.1` é alcançável por outros apps.
- Caminhos presos à raiz do app (`realpath` + prefixo); `dados/token` e `.git`
  são recusados.
- Chave de API nunca volta inteira pela interface (mascarada) e fica em
  `dados/segredos.json` com permissão 600.
- Nada de `prompt()`/`confirm()` na UI: a WebView do p4a não implementa
  `onJsPrompt`.

## Limites conhecidos

1. `fork()` em processo multithread pode travar o filho num lock herdado — o
   pai mata por prazo, mas esse risco existe (é o preço do timeout duro).
2. Editar `.py` não muda o que está rodando: use **Limpar .pyc** e
   **Reiniciar app** (Backend).
3. `www/` editado dentro do APK sobrevive entre aberturas, mas é substituído
   quando o APK for atualizado.
4. Sem root: `sh` limitado ao UID do app (toybox).
5. Sites com `X-Frame-Options` não abrem no quadro interno.

## Próximos passos

- **F2**: upload/download na UI, log persistido na tela, sessões.
- **F3**: agente LLM com streaming, usando `atenaspy/ferramentas.py`.
- **F4**: keystore para a chave, release assinado.
