# Atenas

Harness de bolso que roda **dentro do próprio APK**: Python embutido servindo
`127.0.0.1` e uma WebView apontando para lá. Sem Termux, sem servidor externo,
sem conta de ninguém.

Versão 0.1.0.

## Abrir

- **APK**: instalar e abrir. Primeiro aparece a tela de boot (`_boot.html`) na
  porta 5002; ao tocar em **Subir servidor**, o servidor principal sobe numa
  porta livre e a WebView carrega `/?t=...`, que deixa o cookie `HttpOnly`.
  Rotação livre (retrato e paisagem).
- **Termux**: `python main.py` — sobe direto em `127.0.0.1:5002` e imprime a URL
  com token. `--porta 0` escolhe uma porta livre.

## Telas

Launcher (`index.html`: sistema e aparelho) e os cartões:

- **Terminal** — comandos no aparelho (shell e Python).
- **Navegador** — WebView nativa, modo usuário/agente, ferramentas `nav_*`.
- **Raiz** — a árvore completa do app (ler, gravar, apagar, baixar) e o log.
- **Chat** — conversa com agente, tarefa acompanhada, markdown, anexos.
- **Configurações** — Provedores e Agentes.

## Configurações

**Provedores** — nome, tipo (OpenAI/Anthropic), endereço, chave, modelos (um por
linha ou vírgula), máximo de tokens, janela de contexto, raciocínio, formato do
raciocínio (nenhum/DeepSeek/OpenRouter), temperatura e stream. Ações: Salvar,
Descobrir modelos, **Testar** (mostra etapa por etapa onde falhou: 401, 404,
modelo inválido, TLS) e Remover. A chave nunca volta para a tela (fica em
`dados/segredos.json`, permissão 600).

**Agentes** — cada agente tem uma casa em `workspace/agentes/<id>/`:

    agente.json    nome, projetos, ferramentas (nomes) e regras ({tipo: parâmetros})
    identidade.md  o prompt do agente, editável no painel
    notas.md       o que a ferramenta `anotar` escreve

Nada vem pronto: sem agente cadastrado, não existe agente. O agente só tem o
que foi marcado nele — nenhuma ferramenta ou regra é implícita. Salvar valida
tudo e recusa com mensagem clara; carregar perdoa um JSON editado à mão.

## Ferramentas e regras (catálogo por pasta)

O laço não conhece nenhuma ferramenta nem regra pelo nome. Ele lê as pastas:

- `atenaspy/modulos/ferramentas/` — 27 ferramentas. Cada arquivo define
  `NOME`, `CATEGORIA`, `DESCRICAO`, `PARAMETROS` (JSON Schema), `PARALELA`,
  `RISCO` (`leitura` | `escrita` | `acao`) e `executar(args, ctx)`.
  Ex.: `listar`, `ler`, `ler_linhas`, `buscar`, `arvore`, `gravar`, `editar`,
  `mover`, `apagar`, `criar_pasta`, `executar`, `checar_sintaxe`, `anotar`,
  `ler_notas`, `ver_imagem`, `web_baixar`, `nav_abrir`/`nav_ver`/`nav_clicar`/
  `nav_digitar`/`nav_rolar`/`nav_voltar`/`nav_print`.
- `atenaspy/modulos/regras/` — 9 tipos de regra, com ganchos declarados:
  `aprovacao`, `chamadas`, `paralelo`, `passos`, `repeticao`,
  `resposta`, `resultado`, `tempo`, `tokens`. Sem regra, sem limite.

Arquivo novo na pasta entra sozinho; arquivo incompleto é recusado.

## Provedores

`atenaspy/provedores/` tem um arquivo por provedor (Google, DeepSeek,
OpenRouter, Token Router, Token Harbor e o genérico). O formato é reconhecido
pelo endereço e pode ser trocado no cartão; o esforço é escolhido por modelo,
na seta ao lado dele no chip do chat.

## Rotas

Todas exigem token (query `?t=`, header `X-Atenas-Token` ou cookie).

```
GET  /api/sistema · /api/log · /api/recursos · /api/projetos · /api/ws/projetos
GET  /api/arquivos · /api/arquivo · /api/backups · /api/baixar
GET  /api/fs/lista · /api/fs/ler · /api/fs/baixar
GET  /api/ed/lista · /api/ed/ler · /api/ed/recentes · /api/ed/formatos
GET  /api/previa/atual · /api/provedores · /api/modelos
GET  /api/agentes · /api/agentes/obter · /api/agentes/catalogo
GET  /api/sessoes · /api/sessao · /api/job · /api/jobs/ativos
GET  /api/nav/estado · /api/anexo/ver · /api/ping
POST /api/arquivo · /api/apagar · /api/renomear · /api/pasta · /api/enviar
POST /api/restaurar · /api/fs/apagar · /api/fs/gravar · /api/fs/enviar
POST /api/ed/gravar · /api/ed/apagar · /api/previa · /api/previa/guardar
POST /api/exec · /api/python · /api/reiniciar · /api/limpar-pyc
POST /api/nav/abrir · /api/nav/acao · /api/nav/modo · /api/nav/mostrar · /api/nav/esconder
POST /api/provedores · /api/provedores/descobrir · /api/provedores/testar · /api/provedores/usar · /api/provedores/esforco
POST /api/agentes/salvar · /api/agentes/apagar · /api/agentes/avisos
POST /api/agentes/vincular · /api/agentes/desvincular
POST /api/projetos/criar · /api/projetos/renomear · /api/projetos/apagar
POST /api/sessoes · /api/sessao · /api/sessao/apagar
POST /api/chat          → {job, sessao, base}: cria a tarefa e volta na hora
POST /api/job/parar · /api/job/mensagem
```

A rota `POST /api/subir` só existe no servidor de boot (porta 5002, no APK).

## Chat

O turno roda como **tarefa** (`dados/jobs/<id>.json`), não preso ao pedido: a
tela acompanha por `GET /api/job` e por isso recarregar a página não perde a
resposta. Uma sessão, uma tarefa — o segundo envio entra no job vivo em vez de
abrir outro.

O job guarda a transcrição (`raciocinio`, `passo`, `user`, `assistant`), os
parciais do streaming, o uso informado pelo provedor e a janela de contexto.
`parar` é cooperativo: o turno para no próximo ponto seguro, entre uma leitura
do stream e a próxima ferramenta. O raciocínio pode ser ligado/desligado por
requisição.

## Estrutura

```
main.py               entrada única (Termux | APK), WebView com token, TLS e log
atenaspy/
  __init__.py         __version__ (0.1.0)
  servidor.py         estado do servidor principal (subir, guardar, url_atual)
  boot.py             HTTP mínimo da tela de boot + POST /api/subir (só no APK)
  modulos/
    catalogo.py       descoberta de ferramentas e regras pelas pastas
    agentes.py        CRUD de agentes (nome único, identidade, regras, projetos)
    laco.py           turno do agente: stream, ferramentas e ganchos das regras
    ferramentas/      27 ferramentas
    regras/           9 tipos de regra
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
    projetos.py       projetos = subpastas de workspace/
    sessoes.py        dados/sessoes/<id>/{meta.json,mensagens.jsonl}
    anexos_agente.py  anexos lidos pelo agente (por partes, modo mínimo)
    barras.py         barras do Android (cor e ícones conforme a tela)
    navegador.py      WebView nativa + pontes para o agente
    navegacao.py      histórico e estado da navegação
    permissoes.py     permissões básicas do Android
    segundoplano.py   aviso de execução em segundo plano
    conexao.py        HTTPS e mensagens de rede
  rotas/              estatico · arquivos · arvore · editortexto · previa ·
                      terminal · sistema · provedores · cadastro · projetos ·
                      chat · navegador · anexos
www/                  launcher + 6 telas (sem CDN, sem build); CSS, JS e fontes locais
buildozer.spec        p4a webview, p4a.port = 5002, orientation = all
tests/                unittest: 178 testes (rodam no Termux, sem APK)
tools/                gerar_icones · corrige_buildozer · corrige_webview · corrige_servico
```

## Acesso aos arquivos (projeto `raiz`)

Nada é copiado e nada é atalho: o projeto **`raiz`** é o próprio app. O agente
vinculado a ele lê e grava `atenaspy/`, `www/`, `tests/`, `tools/`, `main.py`,
`buildozer.spec`, `.github/` — os mesmos arquivos que o servidor executa. As
demais opções de projeto são as subpastas de `workspace/`.

A listagem mostra a árvore real, sem esconder `__pycache__`, `.github`, `tests`
ou `.pyc`. Única exceção: `dados/token` (o segredo que autentica a API local)
continua recusado.

## Segurança

- Token em toda rota; `127.0.0.1` é alcançável por outros apps.
- Caminhos presos à raiz (`realpath` + prefixo); `dados/token` e `.git` recusados.
- Chave mascarada na interface; `dados/segredos.json` com permissão 600.
- Ids de sessão e de agente validados por regex antes de virar caminho.
- Agente restrito às ferramentas marcadas nele.

## Limites conhecidos

1. `fork()` em processo multithread pode travar o filho num lock herdado; o pai
   mata por prazo (`runtime.py`).
2. Editar `.py` exige **Limpar .pyc** + **Reiniciar (fechar)** (Backend) e abrir
   o app de novo: `recreate` pode manter o interpretador antigo; encerrar o
   processo é o caminho garantido. Gravar `.py` com erro de sintaxe é
   **recusado** (compila antes).
3. `www/` editado no APK sobrevive entre aberturas, mas é substituído ao
   atualizar o APK.
4. Sem root: `sh` limitado ao UID do app (toybox).
5. `<input type=file>` pode não abrir no WebView; use base64 no Workspace.
6. Conversa com provedor **Anthropic** ainda não implementada: o cartão é aceito
   e validado, mas o chat só fala o protocolo OpenAI.
7. Sites com `X-Frame-Options` não abrem no quadro do Navegador.
8. `css/fontes.css` está no repositório mas não é linkado por nenhuma página:
   as fontes caem em `system-ui`.
9. A porta 5002 do boot não tem tratamento de erro (se já estiver ocupada, o
   processo sai). Só afeta execução manual via `servidor.py` em desenvolvimento.

## Próximos passos

- Tag de baseline e versionamento (`v0.1.0`).
- Keystore para a chave, release assinado, busca em sessões.
- Concluir provedor Anthropic.
