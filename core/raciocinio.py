"""Raciocínio nebuloso: modus ponens generalizado e inferência de Mamdani com conjuntos discretos."""
from __future__ import annotations

import numpy as np

from . import mf as mfmod

# Exercício de inferência de Mamdani com conjuntos discretos
EXERCICIO = {
    "x": ["x1", "x2", "x3"],
    "y": ["y1", "y2"],
    "A1": [0.6, 0.1, 0.4],
    "A2": [0.8, 0.3, 0.2],
    "B1": [0.3, 0.8],
    "B2": [0.7, 0.7],
    "A_linha": [0.5, 0.4, 0.8],
}


def modus_ponens_continuo(x, A, A_linha, y, B):
    """Uma regra (SE x é A ENTÃO y é B) e um fato (x é A').

    w = máx_x min(μ_A'(x), μ_A(x)) e μ_B'(y) = min(w, μ_B(y)).
    """
    inter = np.fmin(A_linha, A)
    w = float(inter.max())
    x_w = float(x[int(np.argmax(inter))])
    return {"w": w, "x_w": x_w, "intersecao": inter, "B_linha": np.fmin(w, B)}


def mamdani_discreto(A_regras, B_regras, A_linha):
    """Inferência de Mamdani com fato nebuloso discreto.

    Para cada regra i: w_i = máx_x min(A'(x), A_i(x)) e B_i' = min(w_i, B_i).
    Conclusão: B' = máx_i B_i'.
    """
    A_linha = np.asarray(A_linha, dtype=float)
    passos = []
    Bs = []
    for A, B in zip(A_regras, B_regras):
        A = np.asarray(A, dtype=float)
        B = np.asarray(B, dtype=float)
        mins = np.fmin(A_linha, A)
        w = float(mins.max())
        Bi = np.fmin(w, B)
        passos.append({"min_x": mins, "w": w, "B_linha": Bi})
        Bs.append(Bi)
    return passos, np.max(np.vstack(Bs), axis=0)


def mamdani_por_relacao(A_regras, B_regras, A_linha):
    """Mesmo resultado pela relação: R_i = A_i × B_i (mínimo), R = R_1 ∪ R_2 e B' = A' ∘ R (máx-min)."""
    Rs = [np.fmin.outer(np.asarray(A, float), np.asarray(B, float)) for A, B in zip(A_regras, B_regras)]
    R = np.max(np.stack(Rs), axis=0)
    A_linha = np.asarray(A_linha, dtype=float)
    B = np.max(np.fmin(A_linha[:, None], R), axis=0)
    return Rs, R, B


def notacao(valores, nomes) -> str:
    """Escreve um conjunto discreto na notação usual: 0,5/x1 + 0,4/x2 + ..."""
    return " + ".join(f"{v:g}".replace(".", ",") + f"/{n}" for v, n in zip(valores, nomes))


# ---------------------------------------------------------------------------
# Variável linguística e modificadores
# ---------------------------------------------------------------------------
MODIFICADORES = {
    "(nenhum)": ("μ", lambda m: m),
    "muito": ("μ²", lambda m: m ** 2),
    "mais ou menos": ("μ^0,5", lambda m: m ** 0.5),
    "extremamente": ("μ^8", lambda m: m ** 8),
    "não": ("1 − μ", lambda m: 1 - m),
    "não muito": ("1 − μ²", lambda m: 1 - m ** 2),
}

IDADE = {
    "novo": ("gbellmf", [20, 2, 0]),
    "meia-idade": ("gbellmf", [15, 2.5, 50]),
    "velho": ("gbellmf", [30, 3, 100]),
}


def termo_idade(termo, modificador, x):
    base = mfmod.avaliar(*IDADE[termo], x)
    return MODIFICADORES[modificador][1](base)
