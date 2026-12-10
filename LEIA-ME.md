# Atenas

Agente de bolso que roda **dentro do próprio APK**: Python embutido servindo
`127.0.0.1:5002` e uma WebView apontando para lá. Sem Termux, sem servidor
externo, sem conta de ninguém — o usuário põe a própria chave de API.

Estado: **F0** (o app nasce vivo). Ainda não há agente, chave, nem ferramentas.

## Rodar agora (Termux, sem APK)

```sh
cd ~/Atenas
python main.py              # http://127.0.0.1:5002
```

A URL impressa já leva o token (`/?t=...`) e deixa um cookie `HttpOnly`, para
as requisições seguintes não precisarem do parâmetro.

Outras formas:

```sh
python main.py --porta 0           # porta livre
curl -H "X-Atenas-Token: $(cat dados/token)" http://127.0.0.1:5002/api/ping
```

## Build do APK

O APK **não** é compilado no tablet (build-tools são x86_64). O build roda no
GitHub Actions a cada push em `main`:

```
push → Actions → artifact "atenas-apk" → instalar no aparelho
```

## Estrutura

```
main.py            entrada de desenvolvimento (Termux/desktop)
android_main.py    entrada dentro do APK (sobe o servidor em thread)
atenaspy/
  servidor.py      porta, host, www/ e dados/
  nucleo/          segurança (token), depois config e storage
  rotas/           estatico.py serve www/ e /api/ping
www/index.html     a página "vivo"
buildozer.spec     empacotamento (p4a, bootstrap webview, arm64-v8a)
```

## Decisões já tomadas

- Porta **5002**, host `127.0.0.1`, token obrigatório em toda rota.
  `127.0.0.1` no Android é alcançável por outros apps: sem token, qualquer um
  leria sessões e chaves.
- Nome `Atenas`, pacote `com.atenas.app`, código novo — o UruChat é só
  referência.
- Nada de Kotlin escrito à mão: o p4a gera a casca Android.
- `medio`/`minimo` do UruChat não foram alterados; este app não os usa.

## Ponto frágil conhecido

O bootstrap `webview` do python-for-android é a parte menos previsível do
plano (versão de NDK, porta esperada pela WebView, receitas). Se a build falhar,
o ajuste é local: `buildozer.spec` e `android_main.py`. Todo o resto é Python
de stdlib, que roda igual no Termux.

## Próximos passos

- **F1** — storage no `filesDir`, config e chaves no Keystore (via pyjnius).
- **F2** — provedores (OpenAI-compatível + Anthropic), streaming, jobs duráveis.
- **F3** — ferramentas: arquivos, web, imagem, `executar_comando` com busybox.
- **F4** — compaction, permissões declarativas, assinatura e release.
