// Testes de contrato da tela de chat: o que o JS procura existe no HTML, o
// que o HTML carrega existe em disco e o CSS respeita as regras da casa.
// Sem navegador: aqui se confere o combinado entre as três camadas, que é
// onde nascem os erros silenciosos (id trocado, classe sem estilo).
const fs = require("fs");
const path = require("path");

const raiz = path.join(__dirname, "..");
const www = path.join(raiz, "www");
const ler = (caminho) => fs.readFileSync(path.join(www, caminho), "utf8");
const existe = (caminho) => fs.existsSync(path.join(www, caminho));

let falhas = 0;
function conferir(nome, condicao, detalhe) {
  if (condicao) {
    console.log("ok    " + nome);
    return;
  }
  falhas += 1;
  console.log("FALHA " + nome + (detalhe ? "  -> " + detalhe : ""));
}

const html = ler("chat.html");
const MODULOS = ["chat.js", "mensagens.js", "menu.js", "markdown.js", "tempo.js",
  "uso.js", "campo.js", "anexos.js", "reconectar.js"];
const FOLHAS = ["chat.css", "markdown.css", "uso.css", "tema.css"];

// ---------- 1. ids que o JS procura ----------
const ids = new Set();
for (const modulo of MODULOS) {
  const fonte = ler("js/" + modulo);
  for (const achado of fonte.matchAll(/getElementById\("([^"]+)"\)/g)) {
    ids.add(achado[1]);
  }
}
const semId = [...ids].filter((id) => !html.includes('id="' + id + '"'));
conferir("todo id usado pelos módulos existe no chat.html", semId.length === 0,
  semId.join(", "));

// ---------- 2. data-uso da faixa ----------
const faixa = ler("js/uso.js");
const chaves = [...faixa.matchAll(/"(turnos|etapas|entrada|saida|cache|contexto)"/g)]
  .map((achado) => achado[1]);
const semDado = [...new Set(chaves)].filter((chave) => !html.includes('data-uso="' + chave + '"'));
conferir("a faixa de uso tem todos os marcadores no HTML", semDado.length === 0,
  semDado.join(", "));

// ---------- 3. arquivos que o HTML carrega ----------
const referencias = [...html.matchAll(/(?:src|href)="\/([^"]+)"/g)].map((a) => a[1]);
const ausentes = referencias.filter((caminho) => !existe(caminho));
conferir("todo arquivo citado no chat.html existe em www/", ausentes.length === 0,
  ausentes.join(", "));
const carregados = referencias.filter((caminho) => caminho.startsWith("js/"));
const faltando = MODULOS.map((nome) => "js/" + nome)
  .filter((caminho) => !carregados.includes(caminho));
conferir("todos os módulos estão no HTML na ordem certa", faltando.length === 0,
  faltando.join(", "));
// chat.js depende dos outros módulos: tem de vir depois deles. (Antes daqui
// se exigia que fosse o último <script> da página, o que deixou de valer
// quando entraram os scripts do live, do painel direito e do mascote.)
const posicao = (nome) => carregados.indexOf("js/" + nome);
conferir("chat.js vem depois dos módulos de que depende",
  MODULOS.every((nome) => nome === "chat.js" || posicao(nome) < posicao("chat.js")),
  MODULOS.filter((nome) => nome !== "chat.js" && posicao(nome) > posicao("chat.js")).join(", "));
conferir("o HTML não tem script inline", !/<script(?![^>]*\bsrc=)[^>]*>/.test(html));
for (const folha of FOLHAS) {
  conferir("folha carregada: " + folha, referencias.includes("css/" + folha));
}

// ---------- 4. CSS da casa ----------
for (const folha of FOLHAS) {
  const css = ler("css/" + folha);
  conferir(folha + " sem !important", !css.includes("!important"));
}

// ---------- 5. classes que o JS cria têm estilo ----------
const css = FOLHAS.map((folha) => ler("css/" + folha)).join("\n")
  + ler("css/paineis.css");
const CLASSES = ["msg", "user", "assistant", "texto", "vivo", "aviso", "pens", "corpo",
  "passos", "passos-corpo", "passo", "passo-saida", "erro", "seta", "turno-tempo",
  "menu", "menu-grupo", "menu-bloco", "menu-item", "menu-nivel", "menu-sub",
  "cod", "cod-cab", "cod-lang", "cod-copiar", "copiado", "md",
  "anexo-previa", "anexo-item", "anexo-nome", "anexo-remover", "anexo-fala",
  "descer", "visivel", "tempo", "tempo-relogio", "tempo-rotulo", "uso", "uso-i",
  "caixa", "caixa-barra", "chip", "enviar", "parar", "ico", "espaco",
  "aviso-rede", "caminho"];
const semEstilo = CLASSES.filter((classe) => !css.includes("." + classe));
conferir("toda classe desenhada pelo JS tem estilo", semEstilo.length === 0,
  semEstilo.join(", "));

// ---------- 6. todo AtenasX usado está definido ----------
const fontes = fs.readdirSync(path.join(www, "js"))
  .filter((nome) => nome.endsWith(".js"))
  .map((nome) => ler("js/" + nome));
const definidos = new Set();
for (const fonte of fontes) {
  for (const achado of fonte.matchAll(/const (Atenas[A-Za-z]*)\s*=/g)) {
    definidos.add(achado[1]);
  }
  for (const achado of fonte.matchAll(/window\.(Atenas[A-Za-z]*)\s*=/g)) {
    definidos.add(achado[1]);
  }
}
const usados = new Set();
for (const fonte of fontes) {
  for (const achado of fonte.matchAll(/\b(Atenas[A-Z][A-Za-z]*)\b/g)) {
    usados.add(achado[1]);
  }
}
const orfaos = [...usados].filter((nome) => !definidos.has(nome));
conferir("todo módulo AtenasX usado está definido", orfaos.length === 0,
  orfaos.join(", "));

// ---------- 7. o HTML não usa força nem estilo solto ----------
conferir("chat.html sem style inline", !/\sstyle="/.test(html));

// ---------- 8. regras do turno na tela ----------
const chat = ler("js/chat.js");
const mensagens = ler("js/mensagens.js");

// O botão nunca fica desabilitado: com o turno rodando ele vira "Parar".
conferir("botão de enviar nunca fica desabilitado",
  !/botaoEnviar\.disabled\s*=\s*(true|ocupado|Boolean)/.test(chat));

// Sem sessão o envio avisa e para — não cria sessão e envia duas vezes.
conferir("envio sem sessão não duplica a mensagem",
  /if \(!sessao\) \{\s*\n\s*avisar\(/.test(chat));

// Mensagem recusada no fim do turno vira turno novo, não some.
conferir("mensagem recusada no fim do turno é reenviada",
  /enviarTextoNoJob\(texto\)\) \{ return; \}/.test(chat));

// O resultado do passo casa pelo id da chamada.
conferir("resultado do passo casa por id",
  /dataset\.id/.test(mensagens) && /tool_call_id/.test(mensagens));

// O raciocínio vivo não apaga a si mesmo ao ser criado.
conferir("raciocínio vivo não se autoapaga",
  /function raciocinio\(conteudo, manterVivo\)/.test(mensagens));

console.log(falhas ? "\n" + falhas + " falha(s)" : "\ntudo certo");
process.exit(falhas ? 1 : 0);