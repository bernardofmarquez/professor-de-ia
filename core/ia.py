"""Camada de IA generativa (Gemini ou OpenAI) com registro das interações.

Todas as chamadas passam por ``gerar``, que grava prompt e resposta em
``logs/interacoes_ia.jsonl``. Esse arquivo documenta o uso de IA no
trabalho e pode ser baixado na página de validação.
"""
from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
LOG = RAIZ / "logs" / "interacoes_ia.jsonl"

PROVEDORES = {
    "offline": "Modo offline (sem IA, explicações por regras)",
    "gemini": "Google Gemini",
    "openai": "OpenAI",
}
MODELOS_PADRAO = {"gemini": "gemini-3.5-flash", "openai": "gpt-5-mini"}
# Modelos tentados, nesta ordem, quando o escolhido está sobrecarregado ou indisponível para a chave
MODELOS_RESERVA = {"gemini": ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"], "openai": ["gpt-5-nano"]}
ultimo_modelo = ""  # modelo que de fato respondeu na última chamada bem-sucedida
TEMPO_LIMITE_S = 60  # uma resposta que demora mais que isso é abandonada e o próximo modelo é tentado
VARIAVEIS_AMBIENTE = {"gemini": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY"}

SISTEMA_BASE = """Você é o tutor virtual do Professor de IA, um programa didático sobre sistemas nebulosos.
Explique conjuntos nebulosos, relações, inferência e controle nebuloso em português do Brasil,
com registro acadêmico direto e precisão técnica, seguindo a bibliografia clássica da área
(Zadeh, Jang, Sun e Mizutani, Klir e Yuan, Mendel, Pedrycz e Gomide).

Regras obrigatórias:
1. Use somente os números fornecidos no CONTEXTO. Nunca invente valores.
2. Grau de pertinência não é probabilidade. Não use "chance" ou "probabilidade" para graus.
3. Use esta terminologia: função característica, função de pertinência, grau de pertinência,
   conjunto ordinário, singleton, α-corte, t-norma, s-norma (t-conorma), complemento de Zadeh,
   Sugeno e Yager, relação nebulosa, composição max-min, variável linguística, modus ponens
   generalizado, modelos de Mamdani, Sugeno e Tsukamoto, centro de gravidade, média dos máximos.
4. Funções de pertinência seguem a notação do MATLAB: trimf [a b c], trapmf [a b c d],
   gaussmf [σ c], gbellmf [a b c], sigmf [a c].
5. Não traga assuntos que não foram pedidos. Se não tiver certeza, diga isso claramente.
   Não mencione aulas, slides, notas de aula ou disciplina. Explique o conteúdo por si só.
6. Seja conciso. Prefira frases curtas, sem travessões e sem ponto e vírgula.
7. Para fórmulas use LaTeX entre $$ ... $$ em linha própria.
"""

NIVEIS = {
    "Iniciante": "Iniciante. Comece com uma analogia do dia a dia. Use linguagem simples, sem fórmulas e sem símbolos matemáticos.",
    "Intermediário": "Intermediário. Combine a intuição com o formalismo. Use no máximo uma fórmula, se ela ajudar.",
    "Avançado": "Avançado. Use notação formal, com as definições em fórmulas LaTeX, e termos técnicos precisos. Não use analogias.",
}


def arredondar(obj, digitos: int = 4):
    """Arredonda os números de um contexto (4 algarismos significativos) para a IA não copiar dízimas longas."""
    if isinstance(obj, bool) or obj is None:
        return obj
    if isinstance(obj, float) or type(obj).__name__.startswith("float"):
        return float(f"{float(obj):.{digitos}g}")
    if isinstance(obj, dict):
        return {k: arredondar(v, digitos) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [arredondar(v, digitos) for v in obj]
    return obj

PROMPT_GERADOR = SISTEMA_BASE + """
Agora você projeta sistemas de inferência nebulosa do tipo Mamdani para fins didáticos.
Responda SOMENTE com um objeto JSON neste formato:
{
 "nome": "texto curto",
 "descricao": "1 ou 2 frases",
 "justificativa": "3 a 5 frases explicando a escolha das variáveis, dos termos e das regras",
 "entradas": [{"nome": "sem_espacos", "unidade": "texto", "universo": [min, max],
               "termos": [{"nome": "sem_espacos", "tipo": "trimf" | "trapmf" | "gaussmf", "params": [...]}]}],
 "saida": {mesmo formato de uma entrada},
 "regras": [{"se": {"nome_da_entrada": "nome_do_termo"}, "entao": "termo_da_saida"}]
}
Restrições:
- 2 ou 3 entradas e 1 saída. De 3 a 5 termos por variável.
- Parâmetros na ordem do MATLAB. trimf: [a, b, c] com a <= b <= c. trapmf: [a, b, c, d] com a <= b <= c <= d.
  gaussmf: [σ, c] com σ > 0 (σ primeiro, centro depois).
- Parâmetros dentro do universo. Termos extremos como ombros trapezoidais, por exemplo [min, min, b, c].
- Termos vizinhos se sobrepõem para que todo ponto do universo tenha pertinência de pelo menos 0,05 em algum termo.
- Base de regras completa. Com 2 entradas, uma regra para cada combinação de termos. Com 3 entradas, cubra todas as regiões (uma regra pode omitir uma entrada).
- Nomes de variáveis e termos sem acentos e sem espaços (use _). Os campos nome, descricao e justificativa são texto em português correto, com acentos.
- Regras coerentes com o funcionamento real do domínio.
"""

PROMPT_QUIZ = SISTEMA_BASE + """
Crie UMA questão de múltipla escolha inédita e tecnicamente correta sobre o conceito pedido.
Responda SOMENTE com JSON:
{"conceito": "...", "pergunta": "...", "alternativas": ["...", "...", "...", "..."], "correta": 0, "explicacao": "..."}
Regras: exatamente 4 alternativas distintas, apenas uma correta, "correta" é o índice (0 a 3) da alternativa certa,
distratores plausíveis, explicação de no máximo 3 frases. Se houver conta, confira o resultado antes de responder.
"""


class RespostaVazia(RuntimeError):
    """O modelo respondeu sem texto. É tratada como as outras falhas: fica no log e o próximo modelo é tentado."""


class IAErro(RuntimeError):
    pass


def chave_ambiente(provedor: str) -> str:
    return os.environ.get(VARIAVEIS_AMBIENTE.get(provedor, ""), "")


# ----------------------------------------------------------------------
# Modo demonstração: reproduz respostas reais registradas no log
# ----------------------------------------------------------------------
# Ativado pela variável de ambiente TUTOR_REPLAY=<caminho do .jsonl>. Serve
# para apresentar ou gravar o programa sem internet, com as respostas que o
# modelo de fato gerou em uma sessão anterior. Nada é inventado: a resposta só é
# usada para o mesmo pedido (mesma pergunta e nível, mesmos valores ou mesmo
# pedido ao gerador). Sem resposta registrada, levanta IAErro e o app cai no modo offline.

_FORMULA = re.compile(r"\$\$.+?\$\$|\$[^$\n]+?\$", re.S)


_INTERVALO = re.compile(r"[\[\(\]]\s*\d+\s*,\s*\d+\s*[\]\)\[]")


def _decimais(trecho: str) -> str:
    return re.sub(r"(?<=\d),(?=\d)", "{,}", trecho)


def _ajustar_formula(formula: str) -> str:
    partes, pos = [], 0
    for m in _INTERVALO.finditer(formula):  # intervalos de inteiros, como [0,1], ficam como estão
        partes += [_decimais(formula[pos:m.start()]), m.group(0)]
        pos = m.end()
    return "".join(partes) + _decimais(formula[pos:])


def virgula_decimal(texto: str) -> str:
    """No LaTeX a vírgula é pontuação e ganha um espaço depois dela, então 0,5 aparece como "0, 5".
    Dentro das fórmulas, a vírgula entre dois dígitos vira {,}, a forma usual da vírgula decimal.
    Intervalos de inteiros, como [0,1] ou [10,40], continuam com a vírgula de separação."""
    return _FORMULA.sub(lambda m: _ajustar_formula(m.group(0)), texto)


def modo_replay() -> bool:
    return bool(os.environ.get("TUTOR_REPLAY"))


def _entradas_replay() -> list[dict]:
    caminho = Path(os.environ.get("TUTOR_REPLAY", ""))
    if not caminho.is_file():
        return []
    entradas = []
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        try:
            e = json.loads(linha)
        except json.JSONDecodeError:
            continue
        if e.get("resposta") and e.get("mensagens"):
            entradas.append(e)
    return entradas


def modelo_replay() -> str:
    """Modelo configurado na sessão gravada (o pedido, mesmo que um de reserva tenha respondido)."""
    entradas = _entradas_replay()
    if not entradas:
        return ""
    return entradas[-1].get("modelo_pedido") or entradas[-1].get("modelo", "")


def _normalizar_texto(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip().casefold()


def _resposta_replay(origem: str, mensagens: list[dict], nivel: str) -> tuple[str, str]:
    """Escolhe a resposta registrada que corresponde a esta chamada."""
    candidatas = [e for e in _entradas_replay() if e.get("origem") == origem]
    if not candidatas:
        raise IAErro(f"modo demonstração sem resposta registrada para '{origem}'")
    if origem == "gerador":
        # A última sessão do gerador com o mesmo pedido guarda no histórico todas as tentativas
        mesmas = [e for e in candidatas if _normalizar_texto(e["mensagens"][0]["content"])
                  == _normalizar_texto(mensagens[0]["content"])]
        if not mesmas:
            raise IAErro("modo demonstração sem resposta registrada para este pedido")
        ultima = mesmas[-1]
        sequencia = [m["content"] for m in ultima["mensagens"] if m["role"] == "assistant"] + [ultima["resposta"]]
        tentativa = sum(1 for m in mensagens if m["role"] == "assistant")
        if tentativa >= len(sequencia):
            raise IAErro("modo demonstração sem mais tentativas registradas")
        return sequencia[tentativa], ultima.get("modelo", "")
    if origem == "tutor":
        pergunta = mensagens[-1]["content"].split("PERGUNTA DO ESTUDANTE:")[-1]
        mesmas = [e for e in candidatas
                  if _normalizar_texto(e["mensagens"][-1]["content"].split("PERGUNTA DO ESTUDANTE:")[-1])
                  == _normalizar_texto(pergunta)]
        do_nivel = [e for e in mesmas if e.get("nivel") == nivel]
        if not do_nivel:
            raise IAErro("modo demonstração sem resposta registrada para esta pergunta neste nível")
        escolhida = do_nivel[-1]
        return escolhida["resposta"], escolhida.get("modelo", "")
    # Explicações: só vale a resposta gravada para os mesmos valores e o mesmo nível
    atual = _normalizar_texto(_sem_nivel(mensagens[-1]["content"]))
    mesmas = [e for e in candidatas if e.get("nivel", nivel) == nivel
              and _normalizar_texto(_sem_nivel(e["mensagens"][-1]["content"])) == atual]
    if not mesmas:
        raise IAErro(f"modo demonstração sem resposta registrada para estes valores em '{origem}'")
    escolhida = mesmas[-1]
    return escolhida["resposta"], escolhida.get("modelo", "")


def _sem_nivel(texto: str) -> str:
    """Tira o prefixo "NÍVEL DO ESTUDANTE: ..." que gerar() acrescenta antes de enviar ao modelo."""
    return texto.split("\n\n", 1)[-1] if texto.startswith("NÍVEL DO ESTUDANTE:") else texto


def _registrar(entrada: dict) -> None:
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entrada, ensure_ascii=False) + "\n")
    except OSError:
        pass


def ler_log() -> list[dict]:
    if not LOG.exists():
        return []
    linhas = []
    for linha in LOG.read_text(encoding="utf-8").splitlines():
        try:
            linhas.append(json.loads(linha))
        except json.JSONDecodeError:
            continue
    return linhas


def gerar(cfg: dict, mensagens: list[dict], sistema: str = SISTEMA_BASE, json_saida: bool = False,
          origem: str = "") -> str:
    """Envia ``mensagens`` (lista de {role, content}) ao provedor configurado.

    ``cfg`` = {"provedor", "chave", "modelo", "nivel"}. Levanta ``IAErro`` se o
    provedor estiver em modo offline ou a chamada falhar. Erros temporários
    (servidor sobrecarregado) são repetidos e, se persistirem, a chamada passa
    para os modelos de reserva.
    """
    global ultimo_modelo
    if modo_replay():
        texto, ultimo_modelo = _resposta_replay(origem, mensagens, cfg.get("nivel", "Intermediário"))
        time.sleep(float(os.environ.get("TUTOR_REPLAY_ATRASO", "1.6")))
        return texto
    provedor = cfg.get("provedor", "offline")
    if provedor == "offline":
        raise IAErro("modo offline")
    chave = cfg.get("chave") or chave_ambiente(provedor)
    if not chave:
        raise IAErro(f"Informe a chave de API do {PROVEDORES[provedor]} na barra lateral.")
    modelo = cfg.get("modelo") or MODELOS_PADRAO[provedor]
    nivel = cfg.get("nivel", "Intermediário")
    sistema_completo = sistema + "\nNível do estudante: " + NIVEIS.get(nivel, "")
    if not json_saida and mensagens and mensagens[-1]["role"] == "user":
        mensagens = mensagens[:-1] + [{"role": "user", "content": f"NÍVEL DO ESTUDANTE: {NIVEIS.get(nivel, '')}\n\n"
                                                                    + mensagens[-1]["content"]}]

    chamar = _gemini if provedor == "gemini" else _openai if provedor == "openai" else None
    if chamar is None:
        raise IAErro(f"provedor desconhecido: {provedor}")
    candidatos = [modelo] + [m for m in MODELOS_RESERVA.get(provedor, []) if m != modelo]
    erros = []
    for i, mod in enumerate(candidatos):
        for espera in ((0, 2, 5) if i == 0 else (0, 3)):
            if espera:
                time.sleep(espera)
            inicio = time.time()
            try:
                texto = chamar(chave, mod, sistema_completo, mensagens, json_saida)
            except IAErro:
                raise
            except Exception as exc:  # noqa: BLE001
                tipo = _tipo_erro(exc)
                erros.append((mod, tipo, str(exc)[:300]))
                if tipo == "sobrecarga":
                    continue  # tenta de novo o mesmo modelo depois de esperar
                break
            else:
                ultimo_modelo = mod
                registro = {"quando": datetime.now().isoformat(timespec="seconds"), "origem": origem, "provedor": provedor,
                            "modelo": mod, "nivel": nivel, "segundos": round(time.time() - inicio, 2),
                            "mensagens": mensagens, "resposta": texto}
                if mod != modelo:
                    registro["modelo_pedido"] = modelo
                _registrar(registro)
                return texto
        if erros[-1][1] in ("chave", "rede", "outro"):
            break  # trocar de modelo não resolve
    _registrar({"quando": datetime.now().isoformat(timespec="seconds"), "origem": origem, "provedor": provedor,
                "modelo": modelo, "mensagens": mensagens, "erro": " | ".join(f"{m}: {e}" for m, _, e in erros)})
    raise IAErro(_mensagem(provedor, erros))


def _tipo_erro(exc) -> str:
    if isinstance(exc, RespostaVazia):
        return "vazia"
    texto = str(exc)
    s = f"{type(exc).__name__} {texto}"
    sl = s.lower()
    m = re.match(r"\s*(?:Error code:\s*)?(\d{3})\b", texto)
    codigo = int(m.group(1)) if m else None
    if codigo == 401 or any(k in s for k in ("API_KEY_INVALID", "API key not valid", "invalid_api_key", "Incorrect API key")):
        return "chave"
    if "timeout" in sl or "timed out" in sl:
        return "lento"
    if codigo in (500, 502, 503, 504) or "UNAVAILABLE" in s or "DEADLINE_EXCEEDED" in s or \
            any(k in sl for k in ("overloaded", "high demand")):
        return "sobrecarga"
    if codigo == 429 or "RESOURCE_EXHAUSTED" in s or "quota" in sl or "rate limit" in sl:
        return "cota"
    if codigo in (403, 404) or any(k in s for k in ("NOT_FOUND", "model_not_found", "PERMISSION_DENIED")):
        return "modelo"
    if any(k in sl for k in ("connect", "getaddrinfo", "name or service", "timed out", "network", "ssl")):
        return "rede"
    return "outro"


def _mensagem(provedor: str, erros: list) -> str:
    nome = PROVEDORES.get(provedor, provedor)
    tipos = [t for _, t, _ in erros]
    if "chave" in tipos:
        return f"A chave de API foi recusada pelo {nome}. Confira se ela foi colada inteira."
    if "rede" in tipos:
        return f"Não foi possível conectar ao {nome}. Confira a conexão com a internet."
    if tipos and all(t in ("sobrecarga", "cota", "modelo", "lento") for t in tipos) and not all(t == "lento" for t in tipos):
        if "sobrecarga" in tipos:
            return f"Os servidores do {nome} estão sobrecarregados agora (erro 503). Tente de novo em alguns minutos."
        if "cota" in tipos:
            return f"O limite de uso da chave no {nome} foi atingido (erro 429). Espere um minuto e tente de novo."
        return "O modelo escolhido não está disponível para esta chave. Confira o campo Modelo na barra lateral."
    if tipos and all(t == "vazia" for t in tipos):
        return f"O {nome} devolveu respostas vazias. Tente de novo em alguns minutos."
    if tipos and all(t == "lento" for t in tipos):
        return f"O {nome} demorou demais para responder. Tente de novo em alguns minutos."
    return f"Falha na chamada ao {nome}: {erros[-1][2] if erros else 'erro desconhecido'}"


def _gemini(chave, modelo, sistema, mensagens, json_saida):
    from google import genai
    from google.genai import types

    cliente = genai.Client(api_key=chave, http_options=types.HttpOptions(timeout=TEMPO_LIMITE_S * 1000))
    conteudos = [
        types.Content(role="user" if m["role"] == "user" else "model", parts=[types.Part.from_text(text=m["content"])])
        for m in mensagens
    ]
    config = types.GenerateContentConfig(
        system_instruction=sistema,
        temperature=0.4,
        response_mime_type="application/json" if json_saida else "text/plain",
    )
    resp = cliente.models.generate_content(model=modelo, contents=conteudos, config=config)
    if not resp.text:
        motivo = getattr(resp.candidates[0], "finish_reason", "") if resp.candidates else "sem candidatos"
        raise RespostaVazia(f"o modelo devolveu uma resposta vazia ({motivo})")
    return resp.text


def _openai(chave, modelo, sistema, mensagens, json_saida):
    from openai import OpenAI

    cliente = OpenAI(api_key=chave)
    kwargs = {}
    if json_saida:
        kwargs["response_format"] = {"type": "json_object"}
    resp = cliente.chat.completions.create(
        model=modelo,
        messages=[{"role": "system", "content": sistema}] + mensagens,
        **kwargs,
    )
    texto = resp.choices[0].message.content
    if not texto:
        raise RespostaVazia(f"o modelo devolveu uma resposta vazia ({resp.choices[0].finish_reason})")
    return texto


def extrair_json(texto: str):
    """Extrai o primeiro objeto JSON de uma resposta (tolera cercas ```json)."""
    texto = texto.strip()
    cerca = re.search(r"```(?:json)?\s*(.*?)```", texto, re.S)
    if cerca:
        texto = cerca.group(1)
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        ini, fim = texto.find("{"), texto.rfind("}")
        if ini >= 0 and fim > ini:
            return json.loads(texto[ini:fim + 1])
        raise


def explicar(cfg: dict, tarefa: str, contexto: dict, origem: str) -> str:
    """Pede ao LLM uma explicação ancorada no contexto numérico do app."""
    prompt = (
        f"TAREFA: {tarefa}\n\n"
        "CONTEXTO (valores calculados pelo programa, use apenas estes números):\n"
        f"```json\n{json.dumps(arredondar(contexto), ensure_ascii=False, indent=1, default=float)}\n```\n"
        "Responda em até 200 palavras, em markdown, com números no formato brasileiro (vírgula decimal) e "
        "no máximo três casas decimais."
    )
    return gerar(cfg, [{"role": "user", "content": prompt}], origem=origem)
