"""Conjuntos nebulosos: funções de pertinência, propriedades e operadores.

Segue a notação usual da literatura e as funções do Fuzzy Logic
Toolbox do MATLAB (trimf, trapmf, gaussmf, gbellmf, sigmf), com os parâmetros
na mesma ordem do MATLAB.
"""
from __future__ import annotations

import numpy as np
import skfuzzy as fuzz

# ---------------------------------------------------------------------------
# Funções de pertinência (mesma ordem de parâmetros do MATLAB)
# ---------------------------------------------------------------------------
TIPOS = {
    "trimf": {
        "nome": "Triangular",
        "params": ["a", "b", "c"],
        "latex": r"\mu(x)=\max\left(\min\left(\frac{x-a}{b-a},\frac{c-x}{c-b}\right),0\right)",
    },
    "trapmf": {
        "nome": "Trapezoidal",
        "params": ["a", "b", "c", "d"],
        "latex": r"\mu(x)=\max\left(\min\left(\frac{x-a}{b-a},1,\frac{d-x}{d-c}\right),0\right)",
    },
    "gaussmf": {
        "nome": "Gaussiana",
        "params": ["σ", "c"],
        "latex": r"\mu(x)=e^{-\frac{(x-c)^2}{2\sigma^2}}",
    },
    "gbellmf": {
        "nome": "Sino generalizada",
        "params": ["a", "b", "c"],
        "latex": r"\mu(x)=\frac{1}{1+\left|\frac{x-c}{a}\right|^{2b}}",
    },
    "sigmf": {
        "nome": "Sigmoidal",
        "params": ["a", "c"],
        "latex": r"\mu(x)=\frac{1}{1+e^{-a(x-c)}}",
    },
}

# nomes antigos ou abreviados aceitos nos sistemas (inclusive os gerados por IA)
APELIDOS = {"tri": "trimf", "trap": "trapmf", "gauss": "gaussmf", "gbell": "gbellmf", "sigmoid": "sigmf",
            "triangular": "trimf", "trapezoidal": "trapmf", "gaussiana": "gaussmf"}


def tipo_canonico(tipo: str) -> str:
    t = str(tipo).strip().lower()
    return APELIDOS.get(t, t)


def avaliar(tipo: str, params, x) -> np.ndarray:
    """Avalia a função de pertinência nos pontos ``x`` (parâmetros como no MATLAB)."""
    x = np.atleast_1d(np.asarray(x, dtype=float))
    p = [float(v) for v in params]
    t = tipo_canonico(tipo)
    if t == "trimf":
        return fuzz.trimf(x, p)
    if t == "trapmf":
        return fuzz.trapmf(x, p)
    if t == "gaussmf":
        sigma, c = p
        return fuzz.gaussmf(x, c, max(sigma, 1e-9))
    if t == "gbellmf":
        a, b, c = p
        return fuzz.gbellmf(x, max(a, 1e-9), b, c)
    if t == "sigmf":
        a, c = p
        return fuzz.sigmf(x, c, a)
    raise ValueError(f"tipo de função de pertinência desconhecido: {tipo}")


def grau(tipo: str, params, x: float) -> float:
    return float(avaliar(tipo, params, [x])[0])


def codigo_matlab(tipo: str, params) -> str:
    vals = " ".join(f"{float(v):g}" for v in params)
    return f"y = {tipo_canonico(tipo)}(x, [{vals}]);"


def validar_params(tipo: str, params) -> list[str]:
    t = tipo_canonico(tipo)
    if t not in TIPOS:
        return [f"tipo '{tipo}' não suportado (use {', '.join(TIPOS)})"]
    n = len(TIPOS[t]["params"])
    if not isinstance(params, (list, tuple)) or len(params) != n:
        return [f"'{t}' exige {n} parâmetros {TIPOS[t]['params']}"]
    try:
        p = [float(v) for v in params]
    except (TypeError, ValueError):
        return ["parâmetros não numéricos"]
    erros = []
    if t in ("trimf", "trapmf") and any(p[i] > p[i + 1] for i in range(n - 1)):
        erros.append(f"parâmetros de '{t}' devem estar em ordem crescente: {p}")
    if t == "gaussmf" and p[0] <= 0:
        erros.append("o σ da gaussiana deve ser positivo")
    if t == "gbellmf" and (p[0] <= 0 or p[1] <= 0):
        erros.append("os parâmetros a e b da sino generalizada devem ser positivos")
    return erros


# ---------------------------------------------------------------------------
# Propriedades
# ---------------------------------------------------------------------------

def suporte(x: np.ndarray, mu: np.ndarray, tol: float = 1e-9):
    """Suporte {x | μ(x) > 0}, com as extremidades onde μ volta a zero na malha."""
    idx = np.where(mu > tol)[0]
    if not idx.size:
        return None
    return float(x[max(idx[0] - 1, 0)]), float(x[min(idx[-1] + 1, len(x) - 1)])


def alfa_corte(x: np.ndarray, mu: np.ndarray, alfa: float) -> list[tuple[float, float]]:
    """Intervalos do α-corte A_α = {x | μ(x) ≥ α}."""
    mask = mu >= alfa - 1e-12
    intervalos, inicio = [], None
    for i, m in enumerate(mask):
        if m and inicio is None:
            inicio = i
        if not m and inicio is not None:
            intervalos.append((float(x[inicio]), float(x[i - 1])))
            inicio = None
    if inicio is not None:
        intervalos.append((float(x[inicio]), float(x[-1])))
    return intervalos


def eh_convexo(x: np.ndarray, mu: np.ndarray, niveis: int = 50) -> bool:
    """Convexo se todos os α-cortes são intervalos (um único trecho)."""
    for a in np.linspace(0.02, max(mu.max(), 0.02), niveis):
        if len(alfa_corte(x, mu, a)) > 1:
            return False
    return True


def eh_singleton(x: np.ndarray, mu: np.ndarray) -> bool:
    idx = np.where(mu > 1e-9)[0]
    return idx.size == 1 and abs(mu[idx[0]] - 1) < 1e-9


# ---------------------------------------------------------------------------
# Operadores nebulosos: complemento, t-normas e s-normas
# ---------------------------------------------------------------------------

def complemento(nome: str, a, parametro: float = 0.0):
    a = np.asarray(a, dtype=float)
    if nome == "Zadeh":
        return 1.0 - a
    if nome == "Sugeno":
        s = parametro
        return (1.0 - a) / (1.0 + s * a)
    if nome == "Yager":
        w = parametro
        return np.clip(1.0 - a ** w, 0.0, 1.0) ** (1.0 / w)
    raise ValueError(nome)


COMPLEMENTOS = {
    "Zadeh": {"latex": r"N(a)=1-a", "parametro": None},
    "Sugeno": {"latex": r"N(a)=\frac{1-a}{1+sa},\quad s\in(-1,\infty)", "parametro": ("s", -0.95, 20.0, 2.0)},
    "Yager": {"latex": r"N(a)=(1-a^w)^{1/w},\quad w\in(0,\infty)", "parametro": ("w", 0.4, 4.0, 2.0)},
}


def _drastico_t(a, b):
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
    return np.where(np.isclose(b, 1.0), a, np.where(np.isclose(a, 1.0), b, 0.0))


def _drastico_s(a, b):
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
    return np.where(np.isclose(b, 0.0), a, np.where(np.isclose(a, 0.0), b, 1.0))


T_NORMAS = {
    "Mínimo": {"f": lambda a, b: np.fmin(a, b), "latex": r"T(a,b)=\min(a,b)", "axiomas_ref": "t1-t6"},
    "Produto": {"f": lambda a, b: np.multiply(a, b), "latex": r"T(a,b)=ab", "axiomas_ref": "t1-t5"},
    "Produto limitado": {"f": lambda a, b: np.fmax(0.0, np.add(a, b) - 1.0), "latex": r"T(a,b)=\max(0,a+b-1)",
                         "axiomas_ref": "t1-t5"},
    "Produto drástico": {"f": _drastico_t,
                         "latex": r"T(a,b)=\begin{cases}a,&b=1\\b,&a=1\\0,&\text{caso contrário}\end{cases}",
                         "axiomas_ref": "t1-t4"},
}

S_NORMAS = {
    "Máximo": {"f": lambda a, b: np.fmax(a, b), "latex": r"S(a,b)=\max(a,b)", "axiomas_ref": "s1-s6"},
    "Soma probabilística": {"f": lambda a, b: np.add(a, b) - np.multiply(a, b), "latex": r"S(a,b)=a+b-ab",
                            "axiomas_ref": "s1-s5"},
    "Soma limitada": {"f": lambda a, b: np.fmin(1.0, np.add(a, b)), "latex": r"S(a,b)=\min(1,a+b)",
                      "axiomas_ref": "s1-s5"},
    "Soma drástica": {"f": _drastico_s,
                      "latex": r"S(a,b)=\begin{cases}a,&b=0\\b,&a=0\\1,&\text{caso contrário}\end{cases}",
                      "axiomas_ref": "s1-s4"},
}

# pares duais em relação ao complemento de Zadeh
DUAIS = {"Mínimo": "Máximo", "Produto": "Soma probabilística", "Produto limitado": "Soma limitada",
         "Produto drástico": "Soma drástica"}


# ---------------------------------------------------------------------------
# Verificação numérica dos axiomas
# ---------------------------------------------------------------------------
_G = np.round(np.linspace(0, 1, 21), 10)


def _continua(f2, passo=1e-3, limite=0.05) -> bool:
    """Continuidade aproximada: nenhum salto maior que ``limite`` em passos de ``passo``."""
    v = np.linspace(0, 1, int(1 / passo) + 1)
    for fixo in np.linspace(0, 1, 11):
        for linha in (f2(v, np.full_like(v, fixo)), f2(np.full_like(v, fixo), v)):
            if np.max(np.abs(np.diff(linha))) > limite:
                return False
    return True


def verificar_tnorma(T) -> dict:
    A, B = np.meshgrid(_G, _G)
    ok = {}
    ok["t1"] = bool(np.isclose(T(0.0, 0.0), 0) and np.allclose(T(_G, np.ones_like(_G)), _G)
                    and np.allclose(T(np.ones_like(_G), _G), _G))
    t2 = True
    for a in _G:
        vals = T(np.full_like(_G, a), _G)
        t2 &= bool(np.all(np.diff(vals) >= -1e-12))
    ok["t2"] = t2
    ok["t3"] = bool(np.allclose(T(A, B), T(B, A)))
    t4 = True
    for c in _G[::4]:
        t4 &= bool(np.allclose(T(A, T(B, c)), T(T(A, B), c)))
    ok["t4"] = t4
    ok["t5"] = _continua(T)
    ok["t6"] = bool(np.allclose(T(_G, _G), _G))
    return ok


def verificar_snorma(S) -> dict:
    A, B = np.meshgrid(_G, _G)
    ok = {}
    ok["s1"] = bool(np.isclose(S(0.0, 0.0), 0) and np.allclose(S(_G, np.zeros_like(_G)), _G)
                    and np.allclose(S(np.zeros_like(_G), _G), _G))
    s2 = True
    for a in _G:
        vals = S(np.full_like(_G, a), _G)
        s2 &= bool(np.all(np.diff(vals) >= -1e-12))
    ok["s2"] = s2
    ok["s3"] = bool(np.allclose(S(A, B), S(B, A)))
    s4 = True
    for c in _G[::4]:
        s4 &= bool(np.allclose(S(A, S(B, c)), S(S(A, B), c)))
    ok["s4"] = s4
    ok["s5"] = _continua(S)
    ok["s6"] = bool(np.allclose(S(_G, _G), _G))
    return ok


def _salto(N, pontos: int) -> float:
    v = np.linspace(0, 1, pontos)
    return float(np.max(np.abs(np.diff(N(v)))))


def verificar_complemento(N) -> dict:
    v = np.linspace(0, 1, 1001)
    n = N(v)
    # n3: em uma função contínua o maior salto diminui quando a malha é refinada
    s_grosso, s_fino = _salto(N, 10001), _salto(N, 1000001)
    return {
        "n1": bool(np.isclose(N(np.array([0.0]))[0], 1) and np.isclose(N(np.array([1.0]))[0], 0)),
        "n2": bool(np.all(np.diff(n) <= 1e-12)),
        "n3": bool(s_fino < 1e-3 or s_fino < 0.5 * s_grosso),
        "n4": bool(np.allclose(N(n), v, atol=1e-6)),
    }


def verificar_de_morgan(T, S, N) -> bool:
    A, B = np.meshgrid(_G, _G)
    return bool(np.allclose(T(A, B), N(S(N(A), N(B))), atol=1e-9)
                and np.allclose(S(A, B), N(T(N(A), N(B))), atol=1e-9))
