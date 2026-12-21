"""Ferramentas do Atenas: um arquivo por ferramenta.

Molde:
    NOME, CATEGORIA, DESCRICAO, PARAMETROS (JSON Schema do objeto de argumentos),
    PARALELA (True se pode rodar junto com outras no mesmo passo),
    RISCO ("leitura" | "escrita" | "acao"),
    executar(args, ctx) -> dict   (erro = levantar exceção; o laço o vira {"erro": ...})

`ctx` traz o que o laço sabe do turno: {"agente": id, "casa": pasta absoluta do agente,
"projetos": [...], "limite_resultado": int ou None}. A ferramenta só lê o que precisa.

Imagem: devolva `_dataUrl` no dict; o laço a tira do texto e a entrega ao modelo.
Importe os módulos pesados do app DENTRO de executar(): o catálogo importa estes
arquivos só para ler os campos acima.
Arquivos que começam com _ são auxiliares: o catálogo os ignora.
"""
