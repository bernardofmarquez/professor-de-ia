"""Relações nebulosas e composição."""
from __future__ import annotations

import numpy as np

from . import mf as mfmod

# Exemplo: R(x, y) = "x é muito maior que y", U = V = {10, 40, 80, 100, 300}
MUITO_MAIOR_U = [10, 40, 80, 100, 300]
MUITO_MAIOR = np.array([
    [0.0, 0.0, 0.0, 0.0, 0.0],
    [0.4, 0.0, 0.0, 0.0, 0.0],
    [0.8, 0.2, 0.0, 0.0, 0.0],
    [1.0, 0.6, 0.2, 0.0, 0.0],
    [1.0, 0.8, 0.4, 0.2, 0.0],
])

# Exercício: X = {1, 2, 3}, Y = {1, 4, 9}, Z = {1, 16, 81}
EXERCICIO_X = [1, 2, 3]
EXERCICIO_Y = [1, 4, 9]
EXERCICIO_Z = [1, 16, 81]
# R1(x, y): linhas x, colunas y
EXERCICIO_R1 = np.array([
    [0.6, 0.1, 0.4],
    [0.5, 0.3, 0.5],
    [0.3, 0.7, 0.9],
])
# R2(y, z): linhas y, colunas z. R2(9, 81) fica indefinido (nan) e a interface usa 0.
EXERCICIO_R2 = np.array([
    [0.1, 0.25, 0.21],
    [0.7, 0.65, 0.72],
    [0.9, 0.10, np.nan],
])


def proximo(x, y):
    """μ_R(x, y) = max{(5 − |x − y|)/5, 0} para "x é próximo de y"."""
    return np.maximum((5.0 - np.abs(np.asarray(x) - np.asarray(y))) / 5.0, 0.0)


def compor(R: np.ndarray, S: np.ndarray, tipo: str = "max-min", tnorma: str = "Mínimo") -> np.ndarray:
    """Composição R∘S: μ(x,z) = máx_y [μ_R(x,y) ⋆ μ_S(y,z)]."""
    R = np.asarray(R, dtype=float)
    S = np.asarray(S, dtype=float)
    if tipo == "max-min":
        op = np.fmin
    elif tipo == "max-produto":
        op = np.multiply
    else:
        op = mfmod.T_NORMAS[tnorma]["f"]
    out = np.zeros((R.shape[0], S.shape[1]))
    for i in range(R.shape[0]):
        for k in range(S.shape[1]):
            out[i, k] = np.max(op(R[i, :], S[:, k]))
    return out


def detalhe(R, S, i, k, tipo="max-min", tnorma="Mínimo"):
    """Termos do máximo para um elemento (i, k), para mostrar a conta passo a passo."""
    R = np.asarray(R, dtype=float)
    S = np.asarray(S, dtype=float)
    op = {"max-min": np.fmin, "max-produto": np.multiply}.get(tipo) or mfmod.T_NORMAS[tnorma]["f"]
    termos = [(float(R[i, j]), float(S[j, k]), float(op(R[i, j], S[j, k]))) for j in range(R.shape[1])]
    return termos, max(t[2] for t in termos)
