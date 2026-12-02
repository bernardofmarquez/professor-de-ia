"""Sistema nebuloso (Mamdani) que aproxima y = x².

Entrada x em [−2, 2] com funções gaussianas igualmente espaçadas e saída y em
[0, 4] com funções triangulares centradas nos valores x² dos centros.
"""
from __future__ import annotations

import numpy as np

from .motor import SistemaFuzzy


def spec_parabola(n: int = 5) -> dict:
    centros = np.linspace(-2.0, 2.0, n)
    delta = centros[1] - centros[0]
    sigma = delta / (2 * np.sqrt(2 * np.log(2)))  # vizinhas se cruzam em 0,5
    entrada = {"nome": "x", "unidade": "", "universo": [-2, 2], "termos": [
        {"nome": f"A{i + 1}", "tipo": "gaussmf", "params": [round(float(sigma), 4), round(float(c), 4)]}
        for i, c in enumerate(centros)]}
    valores = sorted({round(float(c) ** 2, 6) for c in centros})
    termos_saida = []
    for k, v in enumerate(valores):
        esq = valores[k - 1] if k > 0 else v - (valores[1] - v)
        dir_ = valores[k + 1] if k < len(valores) - 1 else v + (v - valores[k - 1])
        termos_saida.append({"nome": f"B{k + 1}", "tipo": "trimf", "params": [round(esq, 4), round(v, 4), round(dir_, 4)]})
    saida = {"nome": "y", "unidade": "", "universo": [0, 4], "termos": termos_saida}
    regras = []
    for i, c in enumerate(centros):
        k = valores.index(round(float(c) ** 2, 6))
        regras.append({"se": {"x": f"A{i + 1}"}, "entao": f"B{k + 1}"})
    return {"nome": "Aproximação de y = x²", "descricao": "Sistema de Mamdani que aproxima y = x² no intervalo [−2, 2].",
            "entradas": [entrada], "saida": saida, "regras": regras,
            "config": {"e": "min", "implicacao": "min", "agregacao": "max", "defuzz": "centroide"}}


def curva(n: int = 5, defuzz: str = "centroide", pontos: int = 161):
    sis = SistemaFuzzy(spec_parabola(n), n_pontos=801)
    xs = np.linspace(-2, 2, pontos)
    ys = np.array([sis.inferir({"x": x}, defuzz=defuzz)["saida"] for x in xs], dtype=float)
    erro = ys - xs ** 2
    return xs, ys, {"erro_rms": float(np.sqrt(np.mean(erro ** 2))), "erro_max": float(np.max(np.abs(erro))),
                    "y_em_0": float(ys[pontos // 2]), "y_em_2": float(ys[-1])}
