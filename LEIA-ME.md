# Atenas

Harness de bolso que roda **dentro do próprio APK**: Python embutido servindo
`127.0.0.1:5002` e uma WebView apontando para lá. Sem Termux, sem servidor
externo, sem conta de ninguém.

Estado: **F3** + tela de configuração completa (Provedores e Agentes).

## Abrir

- **APK**: instalar e abrir. A WebView recebe `/?t=...` e o cookie `HttpOnly`.
  Rotação livre (retrato e paisagem).
- **Termux**: `python main.py` — a URL impressa leva o token.

## Telas (um toque no launcher)

Terminal · Navegador · Workspace · Backend (log, limpar `.pyc`, reiniciar) ·
Frontend · Chat (tarefa acompanhada, markdown, anexos) · **Configurações**.

## Configurações (igual ao UruChat, sem a aba Vozes)

**Provedores** — nome, tipo (OpenAI/Anthropic), endereço, chave, modelos
(um por linha ou vírgula), máximo de tokens, janela de contexto, raciocínio,
formato do raciocínio (nenhum/DeepSeek/OpenRouter), temperatura (vazio = padrão
da API) e stream (padrão/ligado/desligado). Ações: Salvar, Descobrir modelos, **Testar** (mostra etapa por etapa
onde falhou: 401, 404, modelo inválido, TLS) e Remover. A chave nunca volta para a tela (fica em `dados/segredos.json`, 600).

**Agentes** — nome (único), identidade (com contador), modelo (só modelos
cadastrados), modo e projetos vinculados. O modo decide as ferramentas:

| Modo | Ferramentas |
|---|---|
| mínimo | nenhuma (só conversa) |
| médio | listar, ler |
| total | listar, ler, gravar, executar |

Com projetos vinculados, as ferramentas de arquivo só enxergam
`workspace/<projeto>/...`.

## Rotas

Todas exigem token (query `?t=`, header `X-Atenas-Token` ou cookie).

```
GET  /api/ping · /api/sistema · /api/log
GET  /api/arquivos?dir= · /api/arquivo?caminho= · /api/backups?caminho=
GET  /api/baixar?caminho= · /api/sessoes · /api/sessao?id=
GET  /api/provedores · /api/agentes · /api/ws/projetos
POST /api/arquivo · /api/pasta · /api/renomear · /api/apagar · /api/enviar
POST /api/restaurar · /api/exec · /api/python
POST /api/reiniciar · /api/limpar-pyc · /api/navegar
POST /api/provedores · /api/provedores/descobrir · /api/provedores/usar
POST /api/agentes/salvar · /api/agentes/apagar
POST /api/sessoes · /api/sessao · /api/sessao/apagar
GET  /api/job?id= · /api/jobs/ativos · /api/modelos
POST /api/chat            → {job, sessao, base}: cria a tarefa e volta na hora
POST /api/job/parar · /api/job/mensagem
```

## Chat

O turno roda como **tarefa** (`dados/jobs/<id>.json`), não preso ao pedido: a
tela acompanha por `GET /api/job` e por isso recarregar a página não perde a
resposta. Uma sessão, uma tarefa — o segundo envio recebe 409 com o job vivo,
e a tela entra nele em vez de abrir outro.

O job guarda a transcrição (`raciocinio`, `passo`, `user`, `assistant`), os
parciais do streaming, o uso informado pelo provedor (entrada, saída, cache)
e a janela de contexto. `parar` é cooperativo: o turno para no próximo ponto
seguro, entre uma leitura do stream e a próxima ferramenta.

## Estrutura

```
main.py               entrada única (Termux | APK), WebView com token, TLS e log
atenaspy/
  ferramentas.py      fachada: arquivos, execução, provedores, agentes, projetos
  nucleo/
    caminhos.py       raiz/www/dados/workspace/backups + resolução segura
    seguranca.py      token (comparação em tempo constante)
    runtime.py        shell (subprocesso) e Python (fork + SIGKILL)
    backup.py         20 cópias por arquivo antes de gravar
    tls.py            CA do certifi ou /system/etc/security/cacerts (Android)
    config.py         provedores completos, validação, migração e modelo em uso
    provedor.py       GET /models do provedor
    stream.py         SSE do /chat/completions (delta + tool_calls remontadas)
    jobs.py           tarefas do chat (thread, fila, parada, uso, disco)
    agente.py         laço de ferramentas respeitando modo e projetos
    agentes.py        CRUD de agentes (nome único, modelo válido, lixeira)
    projetos.py       projetos = subpastas de workspace/
    sessoes.py        dados/sessoes/<id>/{meta.json,mensagens.jsonl}
  rotas/              estatico · arquivos · terminal · sistema · provedores · agentes · chat
www/                  launcher + 8 telas (sem CDN, sem build), CSS com paisagem
buildozer.spec        p4a webview, p4a.port = 5002, orientation = all
tests/                unittest: 100 testes (rodam no Termux, sem APK)
```

## Acesso aos arquivos (projeto `raiz`)

Nada é copiado e nada é atalho: o projeto **`raiz`** é o próprio app. O agente
vinculado a ele lê e grava `atenaspy/`, `www/`, `tests/`, `tools/`, `main.py`,
`buildozer.spec`, `.github/` — os mesmos arquivos que o servidor executa. As
demais opções de projeto são as subpastas de `workspace/`.

A listagem do Workspace mostra a árvore real, sem esconder `__pycache__`,
`.github`, `tests` ou `.pyc`. Única exceção: `dados/token` (o segredo que
autentica a API local) continua recusado.

## Segurança

- Token em toda rota; `127.0.0.1` é alcançável por outros apps.
- Caminhos presos à raiz (`realpath` + prefixo); `dados/token` e `.git` recusados.
- Chave mascarada na interface; `dados/segredos.json` com permissão 600.
- Ids de sessão e de agente validados por regex antes de virar caminho.
- Agente restrito por modo e por projetos.

## Limites conhecidos

1. `fork()` em processo multithread pode travar o filho num lock herdado; o pai
   mata por prazo.
2. Editar `.py` exige **Limpar .pyc** + **Reiniciar (fechar)** (Backend), e
   abrir o app de novo: `recreate` é rápido mas pode manter o interpretador
   antigo; encerrar o processo é o caminho garantido.
   Gravar `.py` com erro de sintaxe é **recusado** (compila antes), então o
   agente não consegue deixar o app sem abrir por um arquivo inválido.
3. `www/` editado no APK sobrevive entre aberturas, mas é substituído ao
   atualizar o APK.
4. Sem root: `sh` limitado ao UID do app (toybox).
5. `<input type=file>` pode não abrir no WebView; use base64 no Workspace.
6. Conversa com provedor **Anthropic** ainda não implementada: o cartão é
   aceito e validado, mas o chat só fala o protocolo OpenAI.
7. Sites com `X-Frame-Options` não abrem no quadro do Navegador.

## Próximos passos

- **F4**: keystore para a chave, release assinado, busca em sessões.
