"""Escolhas da semana: o Claude pesquisa na web e escolhe filmes e séries nos streamings do Brasil.

Roda toda semana no GitHub (semana.yml) e grava semana.json, que a TV lê. A chave fica só no cofre do GitHub.
"""
import datetime
import json
import sys

import anthropic

SERVICOS = ["Netflix", "Prime Video", "Disney+", "Max", "Apple TV+", "Globoplay", "Paramount+"]

ESQUEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["escolhas"],
    "properties": {
        "escolhas": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["titulo", "titulo_original", "ano", "tipo", "servico", "porque", "trailer_youtube"],
                "properties": {
                    "titulo": {"type": "string"},
                    "titulo_original": {"type": "string"},
                    "ano": {"type": "integer"},
                    "tipo": {"type": "string", "enum": ["filme", "serie"]},
                    "servico": {"type": "string", "enum": SERVICOS},
                    "porque": {"type": "string"},
                    "trailer_youtube": {"type": "string"},
                },
            },
        }
    },
}

hoje = datetime.date.today().isoformat()
pedido = f"""Hoje é {hoje}. Escolha 20 filmes e séries para assistir NESTA semana no Brasil, só no streaming
(assinatura, sem aluguel) de: {", ".join(SERVICOS)}.

Pesquise na web o que estreou ou chegou nesses serviços nos últimos dias, o que está em alta no Brasil e o que a crítica
está elogiando. Misture lançamentos (a maioria) com alguns destaques recentes muito bons. Metade filmes, metade séries,
de serviços variados. Confira que cada título está mesmo disponível no serviço indicado no Brasil hoje.

Para cada um: título em português do Brasil, título original, ano de lançamento (da série: o da 1ª temporada), tipo,
serviço e "porque": uma frase curta (até 110 caracteres), em português, dizendo por que vale ver agora, sem spoiler.
E "trailer_youtube": o código (os 11 caracteres depois de watch?v=) do trailer DUBLADO em português no YouTube, de
preferência do canal oficial do serviço ou do estúdio no Brasil; sem dublado, deixe vazio ("").
Nunca um trailer legendado."""

cliente = anthropic.Anthropic()
with cliente.beta.messages.stream(
    betas=["server-side-fallback-2026-07-01"],
    fallbacks="default",   # se o modelo recusar, outro modelo tenta
    model="claude-opus-5-5",
    max_tokens=64000,
    thinking={"type": "adaptive"},
    output_config={"effort": "medium", "format": {"type": "json_schema", "schema": ESQUEMA}},
    tools=[{"type": "web_search_20260318", "name": "web_search", "max_uses": 30, "user_location": {"type": "approximate", "country": "BR"}}],
    messages=[{"role": "user", "content": pedido}],
) as fluxo:
    resposta = fluxo.get_final_message()

if resposta.stop_reason not in ("end_turn",):
    sys.exit(f"parou sem terminar: {resposta.stop_reason}")
texto = "".join(b.text for b in resposta.content if b.type == "text")
escolhas = json.loads(texto)["escolhas"]
if len(escolhas) < 8:
    sys.exit(f"poucas escolhas: {len(escolhas)}")
with open("semana.json", "w", encoding="utf-8") as f:
    json.dump({"semana": hoje, "escolhas": escolhas}, f, ensure_ascii=False, indent=1)
print(f"{len(escolhas)} escolhas gravadas; uso: {resposta.usage.input_tokens} entrada, {resposta.usage.output_tokens} saída")
