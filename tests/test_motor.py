"""Cálculos do programa conferidos contra o scikit-fuzzy, as fórmulas e os slides."""
import numpy as np
import pytest

from core import aproximacao, modelos
from core import controle as ctl
from core import mf as mfmod
from core import raciocinio as rac
from core import relacoes as rel
from core.biblioteca import SISTEMAS
from core.motor import SistemaFuzzy, resolver_skfuzzy, validar_spec

CASOS = {**SISTEMAS, "controle_com_variacao": ctl.spec_controlador(True), "controle_so_erro": ctl.spec_controlador(False),
         "parabola": aproximacao.spec_parabola(5)}


@pytest.mark.parametrize("chave", list(CASOS))
def test_motor_igual_skfuzzy(chave):
    spec = CASOS[chave]
    sis = SistemaFuzzy(spec)
    rng = np.random.default_rng(0)
    faixa = spec["saida"]["universo"][1] - spec["saida"]["universo"][0]
    for _ in range(40):
        v = {e["nome"]: rng.uniform(*e["universo"]) for e in spec["entradas"]}
        a, b = sis.inferir(v)["saida"], resolver_skfuzzy(spec, v)
        assert abs(a - b) < 1e-3 * faixa


@pytest.mark.parametrize("chave", list(CASOS))
def test_sistemas_validos(chave):
    assert validar_spec(CASOS[chave]) == ([], [])


def test_validador_detecta_problemas():
    ruim = {
        "entradas": [{"nome": "x", "universo": [0, 10], "termos": [
            {"nome": "a", "tipo": "trimf", "params": [0, 0, 3]}, {"nome": "b", "tipo": "trimf", "params": [7, 10, 10]}]}],
        "saida": {"nome": "y", "universo": [0, 1], "termos": [
            {"nome": "p", "tipo": "trimf", "params": [0, 0, 1]}, {"nome": "q", "tipo": "trimf", "params": [0, 1, 1]}]},
        "regras": [{"se": {"x": "a"}, "entao": "p"}, {"se": {"x": "c"}, "entao": "q"}],
    }
    erros, _ = validar_spec(ruim)
    assert any("'c'" in e for e in erros)
    ruim["regras"][1]["se"]["x"] = "b"
    erros, avisos = validar_spec(ruim)
    assert not erros and any("lacuna" in a for a in avisos)


# ----------------------------------------------------------------------
# Unidade 2: funções de pertinência no padrão do MATLAB e operadores
# ----------------------------------------------------------------------

def test_funcoes_formato_matlab():
    x = np.linspace(-5, 15, 2001)
    assert np.allclose(mfmod.avaliar("gaussmf", [1.5, 5], x), np.exp(-((x - 5) ** 2) / (2 * 1.5 ** 2)))
    assert np.allclose(mfmod.avaliar("gbellmf", [2, 4, 6], x), 1 / (1 + np.abs((x - 6) / 2) ** 8))
    assert np.allclose(mfmod.avaliar("sigmf", [2, 4], x), 1 / (1 + np.exp(-2 * (x - 4))))
    assert mfmod.codigo_matlab("gaussmf", [1, 5]) == "y = gaussmf(x, [1 5]);"


def test_alfa_corte_e_convexidade():
    x = np.linspace(0, 100, 2001)
    corte = mfmod.alfa_corte(x, mfmod.avaliar("trimf", [20, 25, 30], x), 0.5)
    assert len(corte) == 1 and corte[0] == pytest.approx((22.5, 27.5), abs=0.06)
    dois = np.fmax(mfmod.avaliar("trimf", [10, 20, 30], x), mfmod.avaliar("trimf", [60, 70, 80], x))
    assert mfmod.eh_convexo(x, mfmod.avaliar("trimf", [20, 25, 30], x)) and not mfmod.eh_convexo(x, dois)


@pytest.mark.parametrize("nome,tabela", [(n, i["axiomas_ref"]) for n, i in mfmod.T_NORMAS.items()])
def test_axiomas_tnormas_iguais_aos_slides(nome, tabela):
    ok = mfmod.verificar_tnorma(mfmod.T_NORMAS[nome]["f"])
    ultimo = int(tabela.split("-t")[1])
    assert all(ok[f"t{i}"] for i in range(1, ultimo + 1))
    assert not any(ok[f"t{i}"] for i in range(ultimo + 1, 7))


@pytest.mark.parametrize("nome,tabela", [(n, i["axiomas_ref"]) for n, i in mfmod.S_NORMAS.items()])
def test_axiomas_snormas_iguais_aos_slides(nome, tabela):
    ok = mfmod.verificar_snorma(mfmod.S_NORMAS[nome]["f"])
    ultimo = int(tabela.split("-s")[1])
    assert all(ok[f"s{i}"] for i in range(1, ultimo + 1))
    assert not any(ok[f"s{i}"] for i in range(ultimo + 1, 7))


@pytest.mark.parametrize("nome,valores", [("Zadeh", [0]), ("Sugeno", [-0.95, -0.7, 0, 2, 20]), ("Yager", [0.4, 0.7, 1, 1.5, 3, 4])])
def test_complementos_atendem_axiomas(nome, valores):
    for p in valores:
        assert all(mfmod.verificar_complemento(lambda a: mfmod.complemento(nome, a, p)).values()), (nome, p)


def test_complemento_descontinuo_detectado():
    degrau = lambda a: np.where(np.asarray(a) < 0.5, 1.0, 0.0)  # noqa: E731
    assert not mfmod.verificar_complemento(degrau)["n3"]


def test_de_morgan_pares_duais():
    N = lambda a: mfmod.complemento("Zadeh", a)  # noqa: E731
    for t, s in mfmod.DUAIS.items():
        assert mfmod.verificar_de_morgan(mfmod.T_NORMAS[t]["f"], mfmod.S_NORMAS[s]["f"], N)
    assert not mfmod.verificar_de_morgan(mfmod.T_NORMAS["Mínimo"]["f"], mfmod.S_NORMAS["Soma limitada"]["f"], N)


# ----------------------------------------------------------------------
# Unidade 3: relações, raciocínio e modelos
# ----------------------------------------------------------------------

def test_exercicio_composicao():
    R2 = np.nan_to_num(rel.EXERCICIO_R2, nan=0.0)
    comp = rel.compor(rel.EXERCICIO_R1, R2, "max-min")
    assert comp[0, 0] == pytest.approx(0.4)
    termos, valor = rel.detalhe(rel.EXERCICIO_R1, R2, 0, 0)
    assert [t[2] for t in termos] == pytest.approx([0.1, 0.1, 0.4]) and valor == pytest.approx(0.4)
    assert rel.compor(rel.EXERCICIO_R1, R2, "max-produto")[0, 0] == pytest.approx(0.36)


def test_relacao_proximo():
    assert rel.proximo(4, 6) == pytest.approx(0.6)
    assert rel.proximo(0, 9) == 0


def test_exercicio_mamdani_discreto():
    E = rac.EXERCICIO
    passos, B = rac.mamdani_discreto([E["A1"], E["A2"]], [E["B1"], E["B2"]], E["A_linha"])
    assert [p["w"] for p in passos] == pytest.approx([0.5, 0.5])
    assert B == pytest.approx([0.5, 0.5])
    _, _, B_rel = rac.mamdani_por_relacao([E["A1"], E["A2"]], [E["B1"], E["B2"]], E["A_linha"])
    assert B_rel == pytest.approx(B)
    assert rac.notacao(B, E["y"]) == "0,5/y1 + 0,5/y2"


def test_modus_ponens():
    x = np.linspace(0, 10, 2001)
    A = mfmod.avaliar("trimf", [1, 3.5, 6], x)
    B = mfmod.avaliar("trimf", [3, 6, 9], x)
    r = rac.modus_ponens_continuo(x, A, A, x, B)
    assert r["w"] == pytest.approx(1.0) and np.allclose(r["B_linha"], B)
    r = rac.modus_ponens_continuo(x, A, mfmod.avaliar("trimf", [4, 5.5, 7], x), x, B)
    assert 0 < r["w"] < 1 and r["B_linha"].max() == pytest.approx(r["w"])


def test_modelos_sugeno_tsukamoto():
    m, s, t = modelos.mamdani(4.4, 5.6), modelos.sugeno(4.4, 5.6), modelos.tsukamoto(4.4, 5.6)
    assert m["w"] == pytest.approx((0.35, 0.1))
    assert s["zi"] == pytest.approx((1.94, 5.32)) and s["z"] == pytest.approx((0.35 * 1.94 + 0.1 * 5.32) / 0.45)
    assert t["zi"] == pytest.approx((4.1, 7.4)) and t["z"] == pytest.approx((0.35 * 4.1 + 0.1 * 7.4) / 0.45)
    assert 0 < m["z"] < 10


def test_parabola():
    _, _, mom = aproximacao.curva(5, "mom")
    assert mom["y_em_0"] == pytest.approx(0) and mom["y_em_2"] == pytest.approx(4)
    _, _, n5 = aproximacao.curva(5, "centroide")
    _, _, n9 = aproximacao.curva(9, "centroide")
    assert n9["erro_rms"] < n5["erro_rms"]


# ----------------------------------------------------------------------
# Controle de nível (Aula 1)
# ----------------------------------------------------------------------

def test_controle_com_variacao_estavel():
    r = ctl.simular(ctl.spec_controlador(True))
    m = r["metricas"]
    assert m["degrau 1"]["sobressinal_%"] < 5 and m["degrau 2"]["acomodacao_s"] is not None
    assert abs(m["perturbação"]["erro_final_m"]) < 0.01


def test_controle_so_erro_oscila_mais():
    com = ctl.simular(ctl.spec_controlador(True))["metricas"]
    so = ctl.simular(ctl.spec_controlador(False))["metricas"]
    assert so["degrau 1"]["sobressinal_%"] > com["degrau 1"]["sobressinal_%"] + 10


def test_controle_regras_do_slide():
    spec = ctl.spec_controlador(False)
    regras = {r["se"]["erro"]: r["entao"] for r in spec["regras"]}
    assert regras["PG"] == "fechar muito" and regras["NG"] == "abrir muito" and regras["ZE"] == "manter"
