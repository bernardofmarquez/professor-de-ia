import numpy as np
import pandas as pd
import streamlit as st

from core import aproximacao
from core import conhecimento as kb
from core import controle as ctl
from core import ia
from core import mf as mfmod
from core import raciocinio as rac
from core import relacoes as rel
from core.biblioteca import SISTEMAS
from core.motor import SistemaFuzzy, resolver_skfuzzy, validar_spec

st.title("Validação e referências")
st.caption("Como o programa garante a precisão técnica do que a IA explica.")

st.markdown(
    "A estratégia tem três camadas. **(1)** Todo número mostrado é calculado pelo programa, com um motor de inferência "
    "próprio conferido contra o scikit-fuzzy. **(2)** O modelo de linguagem recebe esses números e só os explica, sob "
    "regras de prompt que proíbem inventar valores e confundir pertinência com probabilidade. **(3)** Conteúdo gerado "
    "pela IA (sistemas e questões) passa por validação automática antes de ser usado, e cada interação fica registrada."
)

abas = st.tabs(["Teste cruzado", "Conferência com a teoria", "Checkpoints críticos", "Log de uso da IA", "Referências"])

with abas[0]:
    st.markdown("#### Motor próprio x scikit-fuzzy")
    n = st.slider("Amostras aleatórias por sistema", 20, 200, 50, 10)

    @st.cache_data(show_spinner="Executando teste cruzado...")
    def teste_cruzado(n):
        rng = np.random.default_rng(2026)
        casos = [(spec["nome"], spec) for spec in SISTEMAS.values()]
        casos += [("Controle de nível (erro e variação do erro)", ctl.spec_controlador(True)),
                  ("Controle de nível (só o erro)", ctl.spec_controlador(False)),
                  ("Aproximação de y = x² (5 funções)", aproximacao.spec_parabola(5))]
        linhas = []
        for nome, spec in casos:
            sis = SistemaFuzzy(spec)
            difs = []
            for _ in range(n):
                v = {e["nome"]: rng.uniform(*e["universo"]) for e in spec["entradas"]}
                a, b = sis.inferir(v)["saida"], resolver_skfuzzy(spec, v)
                if a is not None and b is not None:
                    difs.append(abs(a - b))
            faixa = spec["saida"]["universo"][1] - spec["saida"]["universo"][0]
            erros, avisos = validar_spec(spec)
            linhas.append({"sistema": nome, "amostras": len(difs), "dif. máxima": max(difs),
                           "dif. média": float(np.mean(difs)), "dif. máx. (% da faixa)": 100 * max(difs) / faixa,
                           "validador": "aprovado" if not erros and not avisos else f"{len(erros)} erros, {len(avisos)} avisos"})
        return linhas

    st.dataframe(pd.DataFrame(teste_cruzado(n)).style.format(
        {"dif. máxima": "{:.1e}", "dif. média": "{:.1e}", "dif. máx. (% da faixa)": "{:.3f} %"}), hide_index=True)
    st.caption("As diferenças vêm da discretização dos universos (o scikit-fuzzy interpola a pertinência das entradas "
               "sobre a malha) e da regra numérica do centro de gravidade.")

    st.markdown("#### Funções de pertinência: notação do MATLAB x fórmula")

    @st.cache_data
    def funcoes():
        x = np.linspace(-5, 15, 4001)
        casos = [
            ("trimf", [1, 4, 8], np.maximum(np.minimum((x - 1) / 3, (8 - x) / 4), 0)),
            ("trapmf", [0, 2, 6, 9], np.maximum(np.minimum(np.minimum((x - 0) / 2, 1), (9 - x) / 3), 0)),
            ("gaussmf", [1.5, 5], np.exp(-((x - 5) ** 2) / (2 * 1.5 ** 2))),
            ("gbellmf", [2, 4, 6], 1 / (1 + np.abs((x - 6) / 2) ** (2 * 4))),
            ("sigmf", [2, 4], 1 / (1 + np.exp(-2 * (x - 4)))),
        ]
        return [{"função": mfmod.codigo_matlab(t, p)[4:-1], "diferença máxima": float(np.max(np.abs(mfmod.avaliar(t, p, x) - f))),
                 "confere": bool(np.allclose(mfmod.avaliar(t, p, x), f, atol=1e-9))} for t, p, f in casos]

    st.dataframe(pd.DataFrame(funcoes()).style.format({"diferença máxima": "{:.1e}"}), hide_index=True,
                 column_config={"confere": st.column_config.CheckboxColumn()})

with abas[1]:
    st.markdown("Propriedades conhecidas da teoria que o programa confere numericamente, e exercícios resolvidos por ele.")

    @st.cache_data
    def conferencia():
        linhas = []

        def faixa(ok):
            chaves = [k for k, v in ok.items() if v]
            nums = [int(k[1:]) for k in chaves]
            return f"{chaves[0][0]}1-{chaves[-1]}" if nums == list(range(1, len(nums) + 1)) else ", ".join(chaves)

        for nome, info in mfmod.T_NORMAS.items():
            calc = faixa(mfmod.verificar_tnorma(info["f"]))
            linhas.append({"item": f"Axiomas da t-norma {nome}", "esperado": info["axiomas_ref"],
                           "fonte": "Klir e Yuan (1995)", "programa": calc, "confere": calc == info["axiomas_ref"]})
        for nome, info in mfmod.S_NORMAS.items():
            calc = faixa(mfmod.verificar_snorma(info["f"]))
            linhas.append({"item": f"Axiomas da s-norma {nome}", "esperado": info["axiomas_ref"],
                           "fonte": "Klir e Yuan (1995)", "programa": calc, "confere": calc == info["axiomas_ref"]})
        ax = mfmod.verificar_complemento(lambda a: mfmod.complemento("Sugeno", a, 2.0))
        linhas.append({"item": "Complemento de Sugeno (s = 2)", "esperado": "n1, n2 e n4", "fonte": "Klir e Yuan (1995)",
                       "programa": ", ".join(k for k, v in ax.items() if v), "confere": ax["n1"] and ax["n2"] and ax["n4"]})
        N = lambda a: mfmod.complemento("Zadeh", a)  # noqa: E731
        for nt, ns in mfmod.DUAIS.items():
            ok = mfmod.verificar_de_morgan(mfmod.T_NORMAS[nt]["f"], mfmod.S_NORMAS[ns]["f"], N)
            fonte = "Jang, Sun e Mizutani (1997)"
            linhas.append({"item": f"De Morgan: {nt} e {ns}", "esperado": "duais", "fonte": fonte,
                           "programa": "duais" if ok else "não duais", "confere": ok})
        x = np.linspace(0, 100, 2001)
        corte = mfmod.alfa_corte(x, mfmod.avaliar("trimf", [20, 25, 30], x), 0.5)
        linhas.append({"item": "α-corte 0,5 de trimf [20 25 30]", "esperado": "22,5 a 27,5", "fonte": "definição de α-corte",
                       "programa": " e ".join(f"{a:g} a {b:g}".replace(".", ",") for a, b in corte),
                       "confere": len(corte) == 1 and abs(corte[0][0] - 22.5) < 0.06 and abs(corte[0][1] - 27.5) < 0.06})
        return linhas

    lin = conferencia()
    st.dataframe(pd.DataFrame(lin), hide_index=True, height=35 * (len(lin) + 1) + 3,
                 column_config={"confere": st.column_config.CheckboxColumn()})

    st.markdown("#### Exercícios resolvidos pelo programa")
    R2 = np.nan_to_num(rel.EXERCICIO_R2, nan=0.0)
    comp = rel.compor(rel.EXERCICIO_R1, R2, "max-min")
    E = rac.EXERCICIO
    passos, B = rac.mamdani_discreto([E["A1"], E["A2"]], [E["B1"], E["B2"]], E["A_linha"])
    _, _, B_rel = rac.mamdani_por_relacao([E["A1"], E["A2"]], [E["B1"], E["B2"]], E["A_linha"])
    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("**Composição max-min de R1 e R2**")
            st.dataframe(pd.DataFrame(comp, index=[f"x={v}" for v in rel.EXERCICIO_X],
                                      columns=[f"z={v}" for v in rel.EXERCICIO_Z]).style.format("{:.2f}"))
    with c2:
        with st.container(border=True):
            st.markdown("**Inferência de Mamdani com conjuntos discretos**")
            st.markdown(f"w1 = {passos[0]['w']:g}, w2 = {passos[1]['w']:g}".replace(".", ","))
            st.markdown(f"B' = {rac.notacao(B, E['y'])}")
            st.caption(f"Pela relação R = (A1 × B1) ∪ (A2 × B2): B' = {rac.notacao(B_rel, E['y'])}.")

with abas[2]:
    st.markdown(
        "Durante o desenvolvimento, as explicações geradas pela IA foram comparadas com a bibliografia. "
        "Os erros mais frequentes viraram checkpoints, tratados no prompt de sistema, no validador ou em uma visualização dedicada."
    )
    st.dataframe(
        pd.DataFrame([{"conceito": c["conceito"], "erro comum em respostas de IA": c["erro_comum"], "formulação correta": c["correto"],
                       "como o app trata": c["como_verificamos"], "fonte": kb.CITACAO_CURTA.get(c["ref"], c["ref"])}
                      for c in kb.CHECKPOINTS]),
        hide_index=True,
    )
    with st.expander("Prompt de sistema usado em todas as chamadas"):
        st.code(ia.SISTEMA_BASE, language="markdown")
    with st.expander("Prompt do gerador de exemplos"):
        st.code(ia.PROMPT_GERADOR, language="markdown")
    with st.expander("Prompt do gerador de questões"):
        st.code(ia.PROMPT_QUIZ, language="markdown")

with abas[3]:
    log = ia.ler_log()
    if not log:
        st.info("Nenhuma interação registrada ainda. Use a IA em qualquer página e volte aqui.", icon=":material/info:")
    else:
        df = pd.DataFrame([{
            "quando": r.get("quando"), "origem": r.get("origem"), "modelo": r.get("modelo", ""),
            "pedido": (r.get("mensagens") or [{}])[-1].get("content", "")[:120] if r.get("mensagens") else str(r.get("questao", ""))[:120],
            "resposta": (r.get("resposta") or r.get("erro") or r.get("comentario") or "")[:160],
        } for r in log])
        c = st.columns(3)
        c[0].metric("Interações", len(log))
        c[1].metric("Falhas", sum(1 for r in log if "erro" in r))
        c[2].metric("Questões reportadas", sum(1 for r in log if r.get("origem") == "quiz_reporte"))
        st.dataframe(df.iloc[::-1], hide_index=True)
    if ia.LOG.exists():
        st.download_button("Baixar log completo (JSONL)", ia.LOG.read_bytes(), file_name="interacoes_ia.jsonl",
                           mime="application/jsonl", icon=":material/download:")

with abas[4]:
    for chave, ref in kb.REFERENCIAS.items():
        st.markdown(f"- {ref}")
