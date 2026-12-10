# Atenas

Harness de bolso que roda **dentro do próprio APK**: Python embutido servindo
`127.0.0.1:5002` e uma WebView apontando para lá. Sem Termux, sem servidor
externo, sem conta de ninguém.

Estado: **F3** — terminal, arquivos, sessões, provedor e agente com ferramentas.

## Abrir

- **APK**: instalar e abrir. A WebView recebe `/?t=...` e o cookie `HttpOnly`;
  nenhuma rota fica aberta. Rotação livre (retrato e paisagem).
- **Termux**: `python main.py` — a URL impressa leva o token.

## Telas (um toque no launcher)

| Tela | O que faz |
|---|---|
| Terminal | comandos shell (`/api/exec`) |
| Navegador | caminhos internos; URL externa pela WebView |
| Workspace | navega/edita/cria/renomeia/apaga/baixa/envia em toda a raiz |
| Backend | `atenaspy/`, log do servidor (atualiza sozinho), limpar `.pyc`, reiniciar |
| Frontend | só `www/`, com Abrir e Recarregar |
| Chat | agente com streaming, sessões persistidas e chamadas de ferramenta |
| API | provedores (lista + formulário, descobrir modelos) e ajustes do agente |

## Rotas

Todas exigem token (query `?t=`, header `X-Atenas-Token` ou cookie).

```
GET  /api/ping · /api/sistema · /api/log
GET  /api/arquivos?dir= · /api/arquivo?caminho= · /api/backups?caminho=
GET  /api/baixar?caminho= · /api/config · /api/config/modelos
GET  /api/sessoes · /api/sessao?id=
POST /api/arquivo · /api/pasta · /api/renomear · /api/apagar · /api/enviar
POST /api/restaurar · /api/exec · /api/python
POST /api/reiniciar · /api/limpar-pyc · /api/navegar
POST /api/config · /api/config/ativo · /api/config/remover · /api/config/testar
POST /api/config/agente · /api/sessoes · /api/sessao · /api/sessao/apagar
POST /api/chat            → text/event-stream (sessao, delta, chamada, resultado, fim)
```

## Estrutura

```
main.py               entrada única (Termux | APK) + WebView com token
atenaspy/
  ferramentas.py      fachada: arquivos, execução e provedores
  nucleo/
    caminhos.py       raiz/www/dados/workspace/backups + resolução segura
    seguranca.py      token (comparação em tempo constante)
    runtime.py        shell (subprocesso) e Python (fork + SIGKILL)
    backup.py         20 cópias por arquivo antes de gravar
    config.py         provedores, chave mascarada e ajustes do agente
    provedor.py       /models do provedor OpenAI-compatível
    stream.py         SSE do /chat/completions (delta + tool_calls remontadas)
    agente.py         laço curto de ferramentas: listar, ler, gravar, executar
    sessoes.py        dados/sessoes/<id>/{meta.json,mensagens.jsonl}
  rotas/              estatico · arquivos · terminal · sistema · config · chat
www/                  launcher + 7 telas (sem CDN, sem build), CSS com paisagem
buildozer.spec        p4a webview, p4a.port = 5002, orientation = sensor
tests/                unittest: 57 testes (rodam no Termux, sem APK)
```

## Segurança

- Token obrigatório em toda rota; `127.0.0.1` é alcançável por outros apps.
- Caminhos presos à raiz (`realpath` + prefixo); `dados/token` e `.git` recusados.
- Chave nunca volta inteira (mascarada) e fica em `dados/segredos.json` (600).
- Id de sessão validado por regex antes de virar caminho.
- Sem `prompt()`/`confirm()`: a WebView do p4a não implementa `onJsPrompt`.

## Limites conhecidos

1. `fork()` em processo multithread pode travar o filho num lock herdado; o pai
   mata por prazo, mas o risco existe (preço do timeout duro).
2. Editar `.py` não muda o que está rodando: **Limpar .pyc** + **Reiniciar app**.
3. `www/` editado no APK sobrevive entre aberturas, mas é substituído ao
   atualizar o APK.
4. Sem root: `sh` limitado ao UID do app (toybox).
5. `<input type=file>` pode não abrir no WebView; use o campo base64 no
   Workspace ou `/api/enviar`.
6. Sites com `X-Frame-Options` não abrem no quadro do Navegador.

## Próximos passos

- **F4**: keystore para a chave, release assinado, sessões com busca.
