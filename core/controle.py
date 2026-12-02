"""Controle de nível de um tanque com as regras de um operador.

Conhecimento objetivo: o modelo físico do tanque
    A dH/dt + C_d a √(2 g H) = Q_i
Conhecimento subjetivo: as regras do operador que abre ou fecha a válvula
de entrada conforme o erro e(t) = h(t) − h_ref(t), por exemplo
    SE erro é positivo grande ENTÃO ação é "fechar muito".
"""
from __future__ import annotations

import numpy as np

from .motor import SistemaFuzzy

G = 9.81
TANQUE = {"A": 0.5, "Cda": 0.0113, "Qmax": 0.1}   # m², m², m³/s
TS = 0.5            # período de amostragem do operador (s)
DT = 0.1            # passo de integração (s)
T_FINAL = 300.0

CENARIO = {"h0": 0.5, "ref1": 1.0, "ref2": 1.4, "t_ref2": 120.0, "t_pert": 210.0, "pert": 0.3}

ERRO = ["NG", "NP", "ZE", "PP", "PG"]
NOME_ERRO = {"NG": "negativo grande", "NP": "negativo pequeno", "ZE": "próximo de zero",
             "PP": "positivo pequeno", "PG": "positivo grande"}
VAR = ["N", "Z", "P"]
NOME_VAR = {"N": "negativa (nível descendo)", "Z": "próxima de zero", "P": "positiva (nível subindo)"}
ACOES = ["fechar muito", "fechar pouco", "manter", "abrir pouco", "abrir muito"]


def _tri(a, b, c):
    return {"tipo": "trimf", "params": [a, b, c]}


def tabela_padrao() -> list[list[str]]:
    """Linhas: erro (NG..PG). Colunas: variação do erro (N, Z, P)."""
    tab = []
    for i in range(5):
        linha = []
        for j in range(3):
            k = int(np.clip(-((i - 2) + (j - 1)), -2, 2)) + 2
            linha.append(ACOES[k])
        tab.append(linha)
    return tab


REGRAS_SO_ERRO = {"NG": "abrir muito", "NP": "abrir pouco", "ZE": "manter", "PP": "fechar pouco", "PG": "fechar muito"}


def spec_controlador(com_variacao: bool = True, tabela=None) -> dict:
    erro = {"nome": "erro", "unidade": "m", "universo": [-0.5, 0.5], "termos": [
        {"nome": "NG", **_tri(-0.5, -0.5, -0.25)}, {"nome": "NP", **_tri(-0.5, -0.25, 0)},
        {"nome": "ZE", **_tri(-0.25, 0, 0.25)}, {"nome": "PP", **_tri(0, 0.25, 0.5)},
        {"nome": "PG", **_tri(0.25, 0.5, 0.5)}]}
    variacao = {"nome": "variação do erro", "unidade": "m/s", "universo": [-0.02, 0.02], "termos": [
        {"nome": "N", **_tri(-0.02, -0.02, 0)}, {"nome": "Z", **_tri(-0.02, 0, 0.02)},
        {"nome": "P", **_tri(0, 0.02, 0.02)}]}
    acao = {"nome": "ação", "unidade": "variação da abertura", "universo": [-0.05, 0.05], "termos": [
        {"nome": "fechar muito", **_tri(-0.05, -0.05, -0.025)}, {"nome": "fechar pouco", **_tri(-0.05, -0.025, 0)},
        {"nome": "manter", **_tri(-0.025, 0, 0.025)}, {"nome": "abrir pouco", **_tri(0, 0.025, 0.05)},
        {"nome": "abrir muito", **_tri(0.025, 0.05, 0.05)}]}
    if com_variacao:
        tabela = tabela or tabela_padrao()
        regras = [{"se": {"erro": e, "variação do erro": v}, "entao": tabela[i][j]}
                  for i, e in enumerate(ERRO) for j, v in enumerate(VAR)]
        entradas = [erro, variacao]
    else:
        regras = [{"se": {"erro": e}, "entao": REGRAS_SO_ERRO[e]} for e in ERRO]
        entradas = [erro]
    return {
        "nome": "Operador do tanque", "descricao": "Regras do operador para a válvula de entrada.",
        "entradas": entradas, "saida": acao, "regras": regras,
        "config": {"e": "min", "implicacao": "min", "agregacao": "max", "defuzz": "centroide"},
    }


def derivada(h: float, u: float, pert: float) -> float:
    """A dH/dt = Q_i − C_d a √(2 g H)."""
    p = TANQUE
    qo = p["Cda"] * (1 + pert) * np.sqrt(2 * G * max(h, 0.0))
    return (p["Qmax"] * u - qo) / p["A"]


def simular(spec: dict, cen: dict = CENARIO) -> dict:
    sis = SistemaFuzzy(spec, n_pontos=401)
    com_variacao = len(sis.entradas) == 2
    n = int(round(T_FINAL / DT)) + 1
    t = np.arange(n) * DT
    ref = np.where(t < cen["t_ref2"], cen["ref1"], cen["ref2"])
    pert = np.where(t >= cen["t_pert"], cen["pert"], 0.0)
    h = np.zeros(n)
    u = np.zeros(n)
    h[0] = cen["h0"]
    passo = int(round(TS / DT))
    u_atual = 0.3
    e_ant = None
    registros = []
    for k in range(n - 1):
        if k % passo == 0:
            e = h[k] - ref[k]
            de = 0.0 if e_ant is None else (e - e_ant) / TS
            entradas = {"erro": e, "variação do erro": de} if com_variacao else {"erro": e}
            r = sis.inferir(entradas)
            du = r["saida"] or 0.0
            u_novo = float(np.clip(u_atual + du, 0.0, 1.0))
            registros.append({"t": float(t[k]), "h": float(h[k]), "ref": float(ref[k]), "erro": float(e),
                              "variacao_erro": float(de), "acao": float(du), "u_ant": u_atual, "u": u_novo,
                              "graus": r["graus"],
                              "regras": [(a["texto"], a["forca"]) for a in r["ativacoes"] if a["forca"] > 1e-6]})
            u_atual, e_ant = u_novo, e
        u[k] = u_atual
        h[k + 1] = max(0.0, h[k] + DT * derivada(h[k], u_atual, pert[k]))
    u[-1] = u_atual
    return {"t": t, "h": h, "u": u, "ref": ref, "registros": registros, "metricas": metricas(t, h, ref, cen)}


def metricas(t, h, ref, cen) -> dict:
    out = {}
    trechos = [("degrau 1", 0.0, cen["h0"], cen["ref1"], cen["t_ref2"]),
               ("degrau 2", cen["t_ref2"], cen["ref1"], cen["ref2"], cen["t_pert"])]
    for nome, t0, ini, alvo, t1 in trechos:
        m = (t >= t0) & (t < t1)
        hs, ts = h[m], t[m]
        amp = alvo - ini
        sob = max(0.0, float(np.max((hs - alvo) / amp))) * 100 if abs(amp) > 1e-9 else 0.0
        fora = np.abs(hs - alvo) > 0.02 * abs(amp)
        acom = None
        if not fora.any():
            acom = 0.0
        else:
            ult = int(np.where(fora)[0].max())
            if ult < len(ts) - 1:
                acom = float(ts[ult] - t0)
        out[nome] = {"sobressinal_%": sob, "acomodacao_s": acom, "erro_final_m": float(hs[-1] - alvo)}
    m = t >= cen["t_pert"]
    out["perturbação"] = {"desvio_max_m": float(np.max(np.abs(h[m] - ref[m]))), "erro_final_m": float(h[-1] - ref[-1])}
    return out
