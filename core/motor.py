"""Motor de inferência nebulosa com rastreio passo a passo.

O motor foi escrito do zero (numpy) para expor cada etapa da inferência
(fuzzificação, ativação das regras, implicação, agregação e
defuzzificação). A função ``resolver_skfuzzy`` resolve o mesmo sistema com
o ``skfuzzy.control`` e serve como checkpoint de precisão técnica.

Formato do sistema (dicionário "spec")::

    {
      "nome": "Climatização",
      "descricao": "...",
      "entradas": [
        {"nome": "temperatura", "unidade": "°C", "universo": [10, 40],
         "termos": [{"nome": "fria", "tipo": "trapmf", "params": [10, 10, 16, 22]}, ...]}
      ],
      "saida": {"nome": "potencia", "unidade": "%", "universo": [0, 100], "termos": [...]},
      "regras": [{"se": {"temperatura": "fria", "umidade": "alta"}, "entao": "baixa"}],
      "config": {"e": "min", "implicacao": "min", "agregacao": "max", "defuzz": "centroide"}
    }
"""
from __future__ import annotations

import copy
import itertools

import numpy as np
import skfuzzy as fuzz

from . import mf as mfmod

DEFUZZ = {
    "centroide": ("centroid", "Centro de gravidade (centroide)"),
    "mom": ("mom", "Média dos máximos"),
}

T_NORMA = {"min": np.fmin, "prod": np.multiply}
IMPLICACAO = {"min": "Mínimo (recorte)", "prod": "Produto"}
AGREGACAO = {"max": np.fmax, "soma_prob": lambda a, b: a + b - a * b}

CONFIG_PADRAO = {"e": "min", "implicacao": "min", "agregacao": "max", "defuzz": "centroide"}


def _achar(nome: str, opcoes) -> str | None:
    """Casa nomes ignorando maiúsculas/minúsculas e espaços."""
    alvo = str(nome).strip().casefold()
    for o in opcoes:
        if str(o).strip().casefold() == alvo:
            return o
    return None


class SistemaFuzzy:
    def __init__(self, spec: dict, n_pontos: int = 501):
        self.spec = copy.deepcopy(spec)
        self.config = {**CONFIG_PADRAO, **self.spec.get("config", {})}
        self.n_pontos = n_pontos
        self.entradas = self.spec["entradas"]
        self.saida = self.spec["saida"]
        self.regras = self._normalizar_regras(self.spec["regras"])
        lo, hi = self.saida["universo"]
        self.x_saida = np.linspace(float(lo), float(hi), n_pontos)
        self.mf_saida = {
            t["nome"]: mfmod.avaliar(t["tipo"], t["params"], self.x_saida) for t in self.saida["termos"]
        }
        # Constantes de Sugeno de ordem zero: centroide de cada termo de saída
        self.const_sugeno = {}
        for nome, mu in self.mf_saida.items():
            area = mu.sum()
            self.const_sugeno[nome] = float((self.x_saida * mu).sum() / area) if area > 0 else float(self.x_saida.mean())

    # ------------------------------------------------------------------
    def _normalizar_regras(self, regras):
        nomes_ent = [e["nome"] for e in self.entradas]
        out = []
        for r in regras:
            se = {}
            for var, termo in r["se"].items():
                v = _achar(var, nomes_ent)
                ent = next(e for e in self.entradas if e["nome"] == v)
                se[v] = _achar(termo, [t["nome"] for t in ent["termos"]])
            entao = _achar(r["entao"], [t["nome"] for t in self.saida["termos"]])
            out.append({"se": se, "entao": entao, "peso": float(r.get("peso", 1.0))})
        return out

    def variavel(self, nome):
        if nome == self.saida["nome"]:
            return self.saida
        return next(e for e in self.entradas if e["nome"] == nome)

    def universo(self, nome, n=None):
        v = self.variavel(nome)
        lo, hi = v["universo"]
        return np.linspace(float(lo), float(hi), n or self.n_pontos)

    def texto_regra(self, i: int) -> str:
        r = self.regras[i]
        conds = " E ".join(f"{var} é {termo}" for var, termo in r["se"].items())
        peso = f" (peso {r['peso']:g})" if r["peso"] != 1 else ""
        return f"SE {conds} ENTÃO {self.saida['nome']} é {r['entao']}{peso}"

    # ------------------------------------------------------------------
    def fuzzificar(self, valores: dict) -> dict:
        graus = {}
        for e in self.entradas:
            lo, hi = e["universo"]
            x = float(np.clip(valores[e["nome"]], lo, hi))
            graus[e["nome"]] = {t["nome"]: mfmod.grau(t["tipo"], t["params"], x) for t in e["termos"]}
        return graus

    def inferir(self, valores: dict, metodo: str = "mamdani", defuzz: str | None = None) -> dict:
        cfg = self.config
        defuzz = defuzz or cfg["defuzz"]
        tnorma = T_NORMA[cfg["e"]]
        graus = self.fuzzificar(valores)

        ativacoes = []
        for i, r in enumerate(self.regras):
            g = [graus[var][termo] for var, termo in r["se"].items()]
            forca = g[0]
            for v in g[1:]:
                forca = float(tnorma(forca, v))
            forca *= r["peso"]
            ativacoes.append({
                "regra": i + 1,
                "texto": self.texto_regra(i),
                "antecedentes": {var: (termo, graus[var][termo]) for var, termo in r["se"].items()},
                "forca": float(forca),
                "consequente": r["entao"],
            })

        res = {
            "metodo": metodo,
            "entradas": {e["nome"]: float(np.clip(valores[e["nome"]], *e["universo"])) for e in self.entradas},
            "graus": graus,
            "ativacoes": ativacoes,
            "saida_nome": self.saida["nome"],
            "saida_unidade": self.saida.get("unidade", ""),
        }

        if metodo == "sugeno":
            w = np.array([a["forca"] for a in ativacoes])
            z = np.array([self.const_sugeno[a["consequente"]] for a in ativacoes])
            res["constantes"] = dict(self.const_sugeno)
            res["saida"] = float((w * z).sum() / w.sum()) if w.sum() > 0 else None
            res["defuzz"] = "média ponderada"
            return res

        # Mamdani: implicação + agregação
        recortes = []
        agregado = np.zeros_like(self.x_saida)
        agreg = AGREGACAO[cfg["agregacao"]]
        for a in ativacoes:
            mu = self.mf_saida[a["consequente"]]
            if cfg["implicacao"] == "min":
                rec = np.fmin(mu, a["forca"])
            else:
                rec = mu * a["forca"]
            recortes.append(rec)
            agregado = agreg(agregado, rec)
        res["recortes"] = recortes
        res["agregado"] = agregado
        res["defuzz"] = defuzz
        res["saida"] = self.defuzzificar(agregado, defuzz)
        return res

    def defuzzificar(self, agregado: np.ndarray, metodo: str) -> float | None:
        if agregado.max() <= 1e-12:
            return None
        return float(fuzz.defuzz(self.x_saida, agregado, DEFUZZ[metodo][0]))

    def todos_defuzz(self, agregado: np.ndarray) -> dict:
        return {k: self.defuzzificar(agregado, k) for k in DEFUZZ}

    # ------------------------------------------------------------------
    def saida_rapida(self, valores: dict, metodo="mamdani") -> float:
        r = self.inferir(valores, metodo=metodo)
        return np.nan if r["saida"] is None else r["saida"]

    def superficie(self, var_x: str, var_y: str, fixos: dict | None = None, n: int = 31, metodo="mamdani"):
        fixos = fixos or {}
        xs = self.universo(var_x, n)
        ys = self.universo(var_y, n)
        Z = np.full((n, n), np.nan)
        base = {e["nome"]: fixos.get(e["nome"], float(np.mean(e["universo"]))) for e in self.entradas}
        for i, yv in enumerate(ys):
            for j, xv in enumerate(xs):
                base[var_x] = xv
                base[var_y] = yv
                Z[i, j] = self.saida_rapida(base, metodo)
        return xs, ys, Z

    def curva(self, var_x: str, fixos: dict | None = None, n: int = 101, metodo="mamdani"):
        fixos = fixos or {}
        xs = self.universo(var_x, n)
        base = {e["nome"]: fixos.get(e["nome"], float(np.mean(e["universo"]))) for e in self.entradas}
        ys = []
        for xv in xs:
            base[var_x] = xv
            ys.append(self.saida_rapida(base, metodo))
        return xs, np.array(ys)


# ----------------------------------------------------------------------
# Checkpoint: mesma inferência com o skfuzzy.control
# ----------------------------------------------------------------------

def resolver_skfuzzy(spec: dict, valores: dict, n_pontos: int = 501) -> float | None:
    """Resolve o sistema com ``skfuzzy.control`` (Mamdani min/max)."""
    from skfuzzy import control as ctrl

    sis = SistemaFuzzy(spec, n_pontos)
    ants = {}
    for e in sis.entradas:
        lo, hi = e["universo"]
        uni = np.linspace(float(lo), float(hi), n_pontos)
        a = ctrl.Antecedent(uni, e["nome"])
        for t in e["termos"]:
            a[t["nome"]] = mfmod.avaliar(t["tipo"], t["params"], uni)
        ants[e["nome"]] = a
    cons = ctrl.Consequent(sis.x_saida, sis.saida["nome"], defuzzify_method=DEFUZZ[sis.config["defuzz"]][0])
    for t in sis.saida["termos"]:
        cons[t["nome"]] = sis.mf_saida[t["nome"]]
    regras = []
    for r in sis.regras:
        termos = [ants[v][t] for v, t in r["se"].items()]
        ant = termos[0]
        for t in termos[1:]:
            ant = ant & t
        regras.append(ctrl.Rule(ant, cons[r["entao"]]))
    sim = ctrl.ControlSystemSimulation(ctrl.ControlSystem(regras))
    for e in sis.entradas:
        lo, hi = e["universo"]
        sim.input[e["nome"]] = float(np.clip(valores[e["nome"]], lo, hi))
    try:
        sim.compute()
        return float(sim.output[sis.saida["nome"]])
    except (ValueError, KeyError, AssertionError):
        return None


# ----------------------------------------------------------------------
# Validação de sistemas (checkpoint crítico para sistemas gerados por IA)
# ----------------------------------------------------------------------

def validar_spec(spec: dict) -> tuple[list[str], list[str]]:
    """Versão protegida de ``_validar``: estruturas inesperadas viram erro."""
    try:
        return _validar(spec)
    except Exception as exc:  # noqa: BLE001
        return [f"estrutura inesperada no sistema: {type(exc).__name__}: {exc}"], []


def _validar(spec: dict) -> tuple[list[str], list[str]]:
    """Verifica estrutura e consistência. Retorna (erros, avisos).

    Erros impedem a construção do sistema. Avisos apontam problemas de
    qualidade (lacunas de cobertura, regras conflitantes, termos sem uso).
    """
    erros, avisos = [], []
    if not isinstance(spec, dict):
        return ["o sistema deve ser um objeto JSON"], []
    for chave in ("entradas", "saida", "regras"):
        if chave not in spec:
            erros.append(f"campo obrigatório ausente: '{chave}'")
    if erros:
        return erros, avisos

    def checar_var(v, papel):
        nome = v.get("nome", "?")
        uni = v.get("universo")
        if not (isinstance(uni, (list, tuple)) and len(uni) == 2):
            erros.append(f"{papel} '{nome}': universo deve ser [mínimo, máximo]")
            return
        try:
            lo, hi = float(uni[0]), float(uni[1])
        except (TypeError, ValueError):
            erros.append(f"{papel} '{nome}': universo não numérico")
            return
        if lo >= hi:
            erros.append(f"{papel} '{nome}': mínimo do universo deve ser menor que o máximo")
            return
        termos = v.get("termos") or []
        if len(termos) < 2:
            erros.append(f"{papel} '{nome}': são necessários ao menos 2 termos linguísticos")
            return
        nomes = [t.get("nome") for t in termos]
        if len({str(n).casefold() for n in nomes}) != len(nomes):
            erros.append(f"{papel} '{nome}': termos com nomes repetidos")
        for t in termos:
            for e in mfmod.validar_params(t.get("tipo"), t.get("params", [])):
                erros.append(f"{papel} '{nome}', termo '{t.get('nome')}': {e}")
        if erros:
            return
        # Cobertura do universo: algum termo deve ter pertinência relevante em todo ponto
        x = np.linspace(lo, hi, 401)
        mu_max = np.max([mfmod.avaliar(t["tipo"], t["params"], x) for t in termos], axis=0)
        buracos = x[mu_max < 0.05]
        if buracos.size:
            avisos.append(
                f"{papel} '{nome}': lacuna de cobertura (nenhum termo com pertinência ≥ 0,05) "
                f"entre {buracos.min():g} e {buracos.max():g}"
            )
        for t in termos:
            mu = mfmod.avaliar(t["tipo"], t["params"], x)
            if mu.max() < 0.5:
                avisos.append(f"{papel} '{nome}', termo '{t['nome']}': quase fora do universo (altura {mu.max():.2f})")

    entradas = spec["entradas"]
    if not isinstance(entradas, list) or not entradas:
        erros.append("'entradas' deve ser uma lista com ao menos uma variável")
        return erros, avisos
    if len(entradas) > 4:
        erros.append("use no máximo 4 entradas")
    for e in entradas:
        checar_var(e, "entrada")
    checar_var(spec["saida"], "saída")
    if erros:
        return erros, avisos

    nomes_ent = [e["nome"] for e in entradas]
    usados_saida = set()
    combinacoes = {}
    regras = spec["regras"]
    if not regras:
        erros.append("o sistema precisa de pelo menos uma regra")
    for k, r in enumerate(regras, 1):
        se = r.get("se") if isinstance(r, dict) else None
        if not isinstance(se, dict) or not se:
            erros.append(f"regra {k}: campo 'se' deve ser um objeto {{variável: termo}}")
            continue
        chave = []
        for var, termo in se.items():
            v = _achar(var, nomes_ent)
            if v is None:
                erros.append(f"regra {k}: variável '{var}' não existe")
                continue
            ent = next(e for e in entradas if e["nome"] == v)
            t = _achar(termo, [x["nome"] for x in ent["termos"]])
            if t is None:
                erros.append(f"regra {k}: termo '{termo}' não existe em '{v}'")
            chave.append((v, t))
        conc = _achar(r.get("entao", ""), [t["nome"] for t in spec["saida"]["termos"]])
        if conc is None:
            erros.append(f"regra {k}: conclusão '{r.get('entao')}' não é termo da saída")
        else:
            usados_saida.add(conc)
        chave = tuple(sorted(chave))
        if chave in combinacoes and combinacoes[chave][1] != conc:
            avisos.append(f"regras {combinacoes[chave][0]} e {k} têm o mesmo antecedente e conclusões diferentes")
        combinacoes.setdefault(chave, (k, conc))
    if erros:
        return erros, avisos

    nao_usados = [t["nome"] for t in spec["saida"]["termos"] if t["nome"] not in usados_saida]
    if nao_usados:
        avisos.append(f"termos de saída sem nenhuma regra: {', '.join(nao_usados)}")

    # Completude da base de regras: amostra o espaço de entrada
    try:
        sis = SistemaFuzzy(spec, n_pontos=201)
        n = {1: 60, 2: 15, 3: 8, 4: 6}[len(entradas)]
        grades = [np.linspace(*map(float, e["universo"]), n) for e in entradas]
        sem_regra = 0
        total = 0
        for ponto in itertools.product(*grades):
            vals = dict(zip(nomes_ent, ponto))
            at = sis.inferir(vals)["ativacoes"]
            total += 1
            if max(a["forca"] for a in at) < 1e-6:
                sem_regra += 1
        if sem_regra:
            avisos.append(
                f"base de regras incompleta: em {100 * sem_regra / total:.0f}% das combinações de entrada "
                "nenhuma regra dispara (a saída fica indefinida)"
            )
    except Exception as exc:  # noqa: BLE001
        erros.append(f"falha ao montar o sistema: {exc}")
    return erros, avisos
