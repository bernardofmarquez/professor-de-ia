"""Biblioteca de sistemas nebulosos prontos (revisados manualmente).

Servem como exemplos na página de inferência e como modo offline do
gerador de exemplos.
"""
import re


def _var(nome, unidade, universo, termos):
    return {
        "nome": nome,
        "unidade": unidade,
        "universo": list(universo),
        "termos": [{"nome": n, "tipo": t, "params": list(p)} for n, t, p in termos],
    }


def _regras(lista, saida_idx=-1):
    """Converte tuplas (dict_antecedente, conclusao) em regras."""
    return [{"se": se, "entao": entao} for se, entao in lista]


CLIMATIZACAO = {
    "nome": "Climatização (ar-condicionado)",
    "descricao": "Eletrodomésticos. Define a potência de refrigeração a partir da temperatura e da umidade do ambiente.",
    "entradas": [
        _var("temperatura", "°C", (16, 36), [
            ("fria", "trapmf", (16, 16, 20, 23)),
            ("agradavel", "trimf", (21, 24, 27)),
            ("quente", "trimf", (25, 29, 33)),
            ("muito_quente", "trapmf", (31, 34, 36, 36)),
        ]),
        _var("umidade", "%", (20, 100), [
            ("seca", "trapmf", (20, 20, 35, 50)),
            ("normal", "trimf", (40, 55, 70)),
            ("umida", "trapmf", (60, 75, 100, 100)),
        ]),
    ],
    "saida": _var("potencia", "%", (0, 100), [
        ("minima", "trapmf", (0, 0, 10, 30)),
        ("baixa", "trimf", (15, 35, 55)),
        ("media", "trimf", (40, 60, 80)),
        ("alta", "trapmf", (65, 85, 100, 100)),
    ]),
    "regras": _regras([
        ({"temperatura": "fria", "umidade": "seca"}, "minima"),
        ({"temperatura": "fria", "umidade": "normal"}, "minima"),
        ({"temperatura": "fria", "umidade": "umida"}, "baixa"),
        ({"temperatura": "agradavel", "umidade": "seca"}, "minima"),
        ({"temperatura": "agradavel", "umidade": "normal"}, "baixa"),
        ({"temperatura": "agradavel", "umidade": "umida"}, "media"),
        ({"temperatura": "quente", "umidade": "seca"}, "media"),
        ({"temperatura": "quente", "umidade": "normal"}, "media"),
        ({"temperatura": "quente", "umidade": "umida"}, "alta"),
        ({"temperatura": "muito_quente", "umidade": "seca"}, "alta"),
        ({"temperatura": "muito_quente", "umidade": "normal"}, "alta"),
        ({"temperatura": "muito_quente", "umidade": "umida"}, "alta"),
    ]),
    "config": {"e": "min", "implicacao": "min", "agregacao": "max", "defuzz": "centroide"},
}

MAQUINA_LAVAR = {
    "nome": "Máquina de lavar",
    "descricao": "Eletrodomésticos. Ajusta o tempo de lavagem pela quantidade de sujeira e de gordura.",
    "entradas": [
        _var("sujeira", "%", (0, 100), [
            ("pouca", "trapmf", (0, 0, 20, 50)),
            ("media", "trimf", (20, 50, 80)),
            ("muita", "trapmf", (50, 80, 100, 100)),
        ]),
        _var("gordura", "%", (0, 100), [
            ("sem", "trapmf", (0, 0, 20, 50)),
            ("media", "trimf", (20, 50, 80)),
            ("muita", "trapmf", (50, 80, 100, 100)),
        ]),
    ],
    "saida": _var("tempo", "min", (0, 60), [
        ("muito_curto", "trapmf", (0, 0, 5, 12)),
        ("curto", "trimf", (5, 15, 25)),
        ("medio", "trimf", (18, 28, 38)),
        ("longo", "trimf", (30, 40, 50)),
        ("muito_longo", "trapmf", (42, 52, 60, 60)),
    ]),
    "regras": _regras([
        ({"sujeira": "pouca", "gordura": "sem"}, "muito_curto"),
        ({"sujeira": "pouca", "gordura": "media"}, "medio"),
        ({"sujeira": "pouca", "gordura": "muita"}, "longo"),
        ({"sujeira": "media", "gordura": "sem"}, "curto"),
        ({"sujeira": "media", "gordura": "media"}, "medio"),
        ({"sujeira": "media", "gordura": "muita"}, "longo"),
        ({"sujeira": "muita", "gordura": "sem"}, "medio"),
        ({"sujeira": "muita", "gordura": "media"}, "longo"),
        ({"sujeira": "muita", "gordura": "muita"}, "muito_longo"),
    ]),
    "config": {"e": "min", "implicacao": "min", "agregacao": "max", "defuzz": "centroide"},
}

ASPIRADOR = {
    "nome": "Aspirador de pó",
    "descricao": "Eletrodomésticos. Escolhe a potência de sucção a partir da sujeira detectada, do tipo de piso e da carga da bateria.",
    "entradas": [
        _var("sujeira", "índice 0-10", (0, 10), [
            ("baixa", "trapmf", (0, 0, 2, 4)),
            ("media", "trimf", (2, 5, 8)),
            ("alta", "trapmf", (6, 8, 10, 10)),
        ]),
        _var("piso", "0 = liso, 10 = tapete", (0, 10), [
            ("duro", "trapmf", (0, 0, 2, 5)),
            ("carpete", "trimf", (2, 5, 8)),
            ("tapete", "trapmf", (5, 8, 10, 10)),
        ]),
        _var("bateria", "%", (0, 100), [
            ("critica", "trapmf", (0, 0, 10, 25)),
            ("ok", "trapmf", (15, 35, 100, 100)),
        ]),
    ],
    "saida": _var("succao", "%", (0, 100), [
        ("economica", "trapmf", (0, 0, 15, 35)),
        ("normal", "trimf", (25, 50, 75)),
        ("turbo", "trapmf", (65, 85, 100, 100)),
    ]),
    "regras": _regras([
        ({"sujeira": "baixa", "piso": "duro", "bateria": "ok"}, "economica"),
        ({"sujeira": "baixa", "piso": "carpete", "bateria": "ok"}, "economica"),
        ({"sujeira": "baixa", "piso": "tapete", "bateria": "ok"}, "normal"),
        ({"sujeira": "media", "piso": "duro", "bateria": "ok"}, "normal"),
        ({"sujeira": "media", "piso": "carpete", "bateria": "ok"}, "normal"),
        ({"sujeira": "media", "piso": "tapete", "bateria": "ok"}, "turbo"),
        ({"sujeira": "alta", "piso": "duro", "bateria": "ok"}, "turbo"),
        ({"sujeira": "alta", "piso": "carpete", "bateria": "ok"}, "turbo"),
        ({"sujeira": "alta", "piso": "tapete", "bateria": "ok"}, "turbo"),
        ({"bateria": "critica"}, "economica"),
    ]),
    "config": {"e": "min", "implicacao": "min", "agregacao": "max", "defuzz": "centroide"},
}

IRRIGACAO = {
    "nome": "Irrigação",
    "descricao": "Gestão de água. Define o tempo de irrigação a partir da umidade do solo e da temperatura do ar.",
    "entradas": [
        _var("umidade_solo", "%", (0, 100), [
            ("seco", "trapmf", (0, 0, 20, 40)),
            ("ideal", "trimf", (30, 50, 70)),
            ("umido", "trapmf", (60, 80, 100, 100)),
        ]),
        _var("temperatura", "°C", (10, 40), [
            ("amena", "trapmf", (10, 10, 18, 25)),
            ("quente", "trimf", (20, 27, 34)),
            ("muito_quente", "trapmf", (30, 36, 40, 40)),
        ]),
    ],
    "saida": _var("tempo_irrigacao", "min", (0, 30), [
        ("nenhum", "trapmf", (0, 0, 2, 6)),
        ("curto", "trimf", (3, 8, 13)),
        ("medio", "trimf", (10, 15, 20)),
        ("longo", "trapmf", (17, 23, 30, 30)),
    ]),
    "regras": _regras([
        ({"umidade_solo": "seco", "temperatura": "amena"}, "medio"),
        ({"umidade_solo": "seco", "temperatura": "quente"}, "longo"),
        ({"umidade_solo": "seco", "temperatura": "muito_quente"}, "longo"),
        ({"umidade_solo": "ideal", "temperatura": "amena"}, "nenhum"),
        ({"umidade_solo": "ideal", "temperatura": "quente"}, "curto"),
        ({"umidade_solo": "ideal", "temperatura": "muito_quente"}, "medio"),
        ({"umidade_solo": "umido", "temperatura": "amena"}, "nenhum"),
        ({"umidade_solo": "umido", "temperatura": "quente"}, "nenhum"),
        ({"umidade_solo": "umido", "temperatura": "muito_quente"}, "curto"),
    ]),
    "config": {"e": "min", "implicacao": "min", "agregacao": "max", "defuzz": "centroide"},
}

SISTEMAS = {
    "climatizacao": CLIMATIZACAO,
    "maquina_lavar": MAQUINA_LAVAR,
    "aspirador": ASPIRADOR,
    "irrigacao": IRRIGACAO,
}

# Palavras-chave para o modo offline do gerador de exemplos
PALAVRAS_CHAVE = {
    "climatizacao": ["clima", "ar", "condicionado", "temperatura", "umidade", "refriger", "aquec", "hvac", "sala"],
    "maquina_lavar": ["lavar", "lavadora", "roupa", "máquina de lavar", "sujeira", "gordura", "lavagem"],
    "aspirador": ["aspirador", "poeira", "limpeza", "piso", "tapete", "robô", "robo"],
    "irrigacao": ["irrigação", "irrigacao", "horta", "solo", "jardim", "água", "agua", "plantação", "estufa", "agricultura"],
}


def escolher_offline(pedido: str) -> str:
    """Escolhe o exemplo da biblioteca com mais palavras-chave no pedido (palavras inteiras ou radicais)."""
    texto = pedido.casefold()
    tokens = re.findall(r"\w+", texto)
    melhor, pontos = "climatizacao", 0
    for chave, palavras in PALAVRAS_CHAVE.items():
        p = 0
        for w in palavras:
            if " " in w:
                p += w in texto
            elif len(w) >= 4:
                p += any(t.startswith(w) for t in tokens)
            else:
                p += w in tokens
        if p > pontos:
            melhor, pontos = chave, p
    return melhor
