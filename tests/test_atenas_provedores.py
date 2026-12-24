"""O que sai para cada provedor, inclusive o passo seguinte a uma ferramenta."""

import io
import json
import tempfile
import unittest
from unittest import mock

from atenaspy import provedores
from atenaspy.nucleo import config, registro_envio, stream

FERRAMENTAS = [{"type": "function", "function": {"name": "ler", "parameters": {}}}]


def alvo(url, modelo, nivel="", **cartao):
    provedor = dict({"url": url, "esforcos": {modelo: nivel} if nivel else {}}, **cartao)
    return {"provedor": provedor, "modelo": modelo, "chave": "x"}


def corpo(url, modelo, nivel="", mensagens=None, **cartao):
    return stream._corpo(alvo(url, modelo, nivel, **cartao),
                         mensagens or [{"role": "user", "content": "oi"}], FERRAMENTAS)


def responder(alvo_, mensagens, deltas):
    sse = "".join("data: %s\n" % json.dumps({"choices": [{"delta": d}]}) for d in deltas)
    with mock.patch("atenaspy.nucleo.conexao.abrir",
                    return_value=io.BytesIO(sse.encode())):
        return list(stream.conversar(alvo_, mensagens, FERRAMENTAS))[-1]["mensagem"]


def chamada(extra=None):
    item = {"index": 0, "id": "c1", "function": {"name": "ler", "arguments": "{}"}}
    if extra:
        item["extra_content"] = extra
    return item


GOOGLE = "https://generativelanguage.googleapis.com/v1beta/openai"
DEEPSEEK = "https://api.deepseek.com/v1"
ROUTER = "https://openrouter.ai/api/v1"
HARBOR = "https://tokenharbor.ai/v1"
RESULTADO = {"role": "tool", "tool_call_id": "c1", "content": "{}"}
CAMPOS = ("reasoning", "reasoning_effort", "thinking")


class Reconhecimento(unittest.TestCase):
    def test_pelo_endereco(self):
        for url, nome in ((GOOGLE, "google"), (DEEPSEEK, "deepseek"), (ROUTER, "openrouter"),
                          ("https://api.tokenrouter.com/v1", "tokenrouter"),
                          (HARBOR, "tokenharbor"), ("https://api.exemplo.com/v1", "nenhum")):
            self.assertEqual(provedores.detectar(url), nome)

    def test_escolha_do_cartao_vale_sobre_o_endereco(self):
        self.assertEqual(provedores.de({"url": GOOGLE, "formato": "nenhum"}).NOME, "nenhum")

    def test_padrao_nao_envia_campo_de_raciocinio(self):
        for url in (GOOGLE, DEEPSEEK, ROUTER, HARBOR, "https://api.exemplo.com/v1"):
            dados = corpo(url, "deepseek-v4-pro")
            self.assertFalse(any(c in dados for c in CAMPOS), url)


class Envio(unittest.TestCase):
    def test_google_so_reasoning_effort(self):
        dados = corpo(GOOGLE, "gemini-4-hydrogen", "medio")
        self.assertEqual(dados["reasoning_effort"], "medium")
        self.assertNotIn("reasoning", dados)
        self.assertNotIn("thinking", dados)

    def test_gemini_3_e_4_nao_oferecem_desligado(self):
        google = provedores.MODULOS["google"]
        self.assertNotIn("desligado", google.niveis("gemini-4-hydrogen"))
        self.assertIn("desligado", google.niveis("gemini-2.5-flash"))
        self.assertNotIn("reasoning_effort", corpo(GOOGLE, "gemini-4-hydrogen", "desligado"))

    def test_deepseek(self):
        dados = corpo(DEEPSEEK, "deepseek-v4-pro", "maximo")
        self.assertEqual((dados["thinking"], dados["reasoning_effort"]),
                         ({"type": "enabled"}, "max"))
        dados = corpo(DEEPSEEK, "deepseek-v4-pro", "desligado")
        self.assertEqual(dados["thinking"], {"type": "disabled"})
        self.assertNotIn("reasoning_effort", dados)

    def test_openrouter(self):
        with mock.patch.object(provedores.openrouter, "_catalogo", return_value={}):
            self.assertEqual(corpo(ROUTER, "a/b", "alto")["reasoning"], {"effort": "high"})
            self.assertEqual(corpo(ROUTER, "a/b", "desligado")["reasoning"], {"enabled": False})

    def test_openrouter_obrigatorio_nao_desliga(self):
        ficha = {"a/b": {"reasoning": {"mandatory": True, "supported_efforts": ["high", "low"]}}}
        with mock.patch.object(provedores.openrouter, "_catalogo", return_value=ficha):
            self.assertEqual(provedores.openrouter.niveis("a/b"), ["baixo", "alto"])

    def test_roteador_por_familia(self):
        self.assertIn("thinking", corpo(HARBOR, "deepseek/deepseek-v4.1-flash", "alto"))
        self.assertEqual(corpo(HARBOR, "claude-haiku-5.5", "baixo")["reasoning_effort"], "low")
        self.assertEqual(provedores.MODULOS["tokenharbor"].niveis("modelo-novo"), [])


class PassoSeguinte(unittest.TestCase):
    """Resposta com ferramenta -> histórico -> nova requisição."""

    def passo(self, url, modelo, deltas, nivel="", **cartao):
        usuario = {"role": "user", "content": "leia"}
        mensagem = responder(alvo(url, modelo, nivel), [usuario], deltas)
        return corpo(url, modelo, nivel, [usuario, mensagem, RESULTADO], **cartao)["messages"][1]

    def test_google_devolve_a_assinatura(self):
        assinatura = {"google": {"thought_signature": "abc"}}
        volta = self.passo(GOOGLE, "gemini-4-hydrogen", [{"tool_calls": [chamada(assinatura)]}])
        self.assertEqual(volta["tool_calls"][0]["extra_content"], assinatura)
        self.assertNotIn("extras", volta)

    def test_google_historico_de_outro_modelo(self):
        antiga = {"role": "assistant", "content": "", "tool_calls": [chamada()]}
        volta = corpo(GOOGLE, "gemini-4-hydrogen", mensagens=[antiga])["messages"][0]
        self.assertIn("thought_signature", volta["tool_calls"][0]["extra_content"]["google"])
        self.assertNotIn("extra_content", antiga["tool_calls"][0])

    def test_deepseek_devolve_reasoning_content(self):
        volta = self.passo(DEEPSEEK, "deepseek-v4-pro",
                           [{"reasoning_content": "pen"}, {"reasoning_content": "sei"},
                            {"tool_calls": [chamada()]}], devolver_raciocinio=True)
        self.assertEqual(volta["reasoning_content"], "pensei")

    def test_sem_a_opcao_o_raciocinio_nao_volta(self):
        volta = self.passo(DEEPSEEK, "deepseek-v4-pro",
                           [{"reasoning_content": "x"}, {"tool_calls": [chamada()]}])
        self.assertNotIn("reasoning_content", volta)

    def test_openrouter_devolve_reasoning_details(self):
        detalhe = {"type": "reasoning.text", "text": "x"}
        with mock.patch.object(provedores.openrouter, "_catalogo", return_value={}):
            volta = self.passo(ROUTER, "a/b", [{"reasoning_details": [detalhe]},
                                               {"tool_calls": [chamada()]}])
        self.assertEqual(volta["reasoning_details"], [detalhe])

    def test_trocar_de_provedor_nao_leva_campo_alheio(self):
        antiga = {"role": "assistant", "content": "", "tool_calls": [chamada({"google": {}})],
                  "extras": {"de": "openrouter", "modelo": "a/b", "reasoning_details": [1]}}
        volta = corpo("https://api.exemplo.com/v1", "m", mensagens=[antiga])["messages"][0]
        self.assertEqual(set(volta), {"role", "content", "tool_calls"})
        self.assertNotIn("extra_content", volta["tool_calls"][0])


class LinhaDoLog(unittest.TestCase):
    def test_conta_o_que_esta_na_requisicao_sem_o_texto(self):
        antiga = {"role": "assistant", "content": "", "extras": {"reasoning_content": "segredo"}}
        for enviar, esperado in ((True, "1 mensagens (7 caracteres)"), (False, "0 mensagens")):
            dados = corpo(DEEPSEEK, "deepseek-v4-pro", "alto", [antiga],
                          devolver_raciocinio=enviar)
            texto = registro_envio.linha("d", dados)
            self.assertIn(esperado, texto)
            self.assertIn("esforço: high", texto)
            self.assertNotIn("segredo", texto)


class EsforcoPorModelo(unittest.TestCase):
    def test_grava_valida_e_sobrevive_a_salvar_o_cartao(self):
        with tempfile.TemporaryDirectory() as pasta:
            cartao = {"nome": "G", "url": GOOGLE, "modelos": "gemini-4-hydrogen", "chave": "k"}
            config.salvar_provedor(pasta, cartao)
            config.definir_esforco(pasta, "g/gemini-4-hydrogen", "alto")
            with self.assertRaises(ValueError):
                config.definir_esforco(pasta, "g/gemini-4-hydrogen", "desligado")
            config.salvar_provedor(pasta, dict(cartao, id="g"))
            self.assertEqual(config.achar(pasta, "g")["esforcos"], {"gemini-4-hydrogen": "alto"})


if __name__ == "__main__":
    unittest.main()
