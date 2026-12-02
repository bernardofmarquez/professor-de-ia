"""Modelos de inferência: Mamdani, Sugeno (funcional) e Tsukamoto.

Usa um sistema didático de duas regras:
    Se (X é A1) e (Y é B1) Então ...
    Se (X é A2) e (Y é B2) Então ...
"""
from __future__ import annotations

import numpy as np
import skfuzzy as fuzz

from . import mf as mfmod

UNIVERSO = (0.0, 10.0)
Z = np.linspace(0.0, 10.0, 1001)

PADRAO = {
    "A1": ("trimf", [0, 2, 6]), "A2": ("trimf", [4, 8, 10]),
    "B1": ("trimf", [0, 3, 7]), "B2": ("trimf", [3, 7, 10]),
    # Mamdani: consequentes são conjuntos nebulosos
    "C1": ("trimf", [0, 2.5, 5]), "C2": ("trimf", [5, 7.5, 10]),
    # Sugeno: consequentes são funções lineares z = p x + q y + r
    "sugeno": [(0.2, 0.1, 0.5), (0.6, 0.3, 1.0)],
    # Tsukamoto: consequentes com funções monotônicas
    "T1": ("crescente", [2, 8]), "T2": ("decrescente", [2, 8]),
}


def monotonica(tipo: str, params, z):
    a, b = params
    z = np.asarray(z, dtype=float)
    subida = np.clip((z - a) / (b - a), 0, 1)
    return subida if tipo == "crescente" else 1 - subida


def inversa_monotonica(tipo: str, params, w: float) -> float:
    """Valor z em que a função monotônica atinge o grau w (Tsukamoto)."""
    a, b = params
    w = float(np.clip(w, 0, 1))
    return a + w * (b - a) if tipo == "crescente" else b - w * (b - a)


def forcas(x: float, y: float, cfg: dict, conectivo: str = "min"):
    graus = {k: mfmod.grau(*cfg[k], x if k[0] == "A" else y) for k in ("A1", "A2", "B1", "B2")}
    juntar = np.fmin if conectivo == "min" else np.multiply
    w1 = float(juntar(graus["A1"], graus["B1"]))
    w2 = float(juntar(graus["A2"], graus["B2"]))
    return graus, w1, w2


def mamdani(x, y, cfg=PADRAO, conectivo="min", defuzz="centroid"):
    graus, w1, w2 = forcas(x, y, cfg, conectivo)
    c1 = mfmod.avaliar(*cfg["C1"], Z)
    c2 = mfmod.avaliar(*cfg["C2"], Z)
    r1, r2 = np.fmin(c1, w1), np.fmin(c2, w2)
    agregado = np.fmax(r1, r2)
    saida = float(fuzz.defuzz(Z, agregado, defuzz)) if agregado.max() > 1e-12 else None
    return {"graus": graus, "w": (w1, w2), "C1": c1, "C2": c2, "C1'": r1, "C2'": r2, "agregado": agregado, "z": saida}


def sugeno(x, y, cfg=PADRAO, conectivo="min"):
    graus, w1, w2 = forcas(x, y, cfg, conectivo)
    (p1, q1, r1), (p2, q2, r2) = cfg["sugeno"]
    z1, z2 = p1 * x + q1 * y + r1, p2 * x + q2 * y + r2
    soma = w1 + w2
    saida = (w1 * z1 + w2 * z2) / soma if soma > 0 else None
    return {"graus": graus, "w": (w1, w2), "zi": (z1, z2), "z": saida}


def tsukamoto(x, y, cfg=PADRAO, conectivo="min"):
    graus, w1, w2 = forcas(x, y, cfg, conectivo)
    z1 = inversa_monotonica(*cfg["T1"], w1)
    z2 = inversa_monotonica(*cfg["T2"], w2)
    soma = w1 + w2
    saida = (w1 * z1 + w2 * z2) / soma if soma > 0 else None
    return {"graus": graus, "w": (w1, w2), "zi": (z1, z2), "z": saida,
            "T1": monotonica(*cfg["T1"], Z), "T2": monotonica(*cfg["T2"], Z)}
