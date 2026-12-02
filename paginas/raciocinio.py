import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import ui
from core import explicacoes
from core import mf as mfmod
from core import modelos
from core import raciocinio as rac

st.title("4. Raciocínio e inferência nebulosa")
st.caption("Variável linguística, regra nebulosa, modus ponens generalizado e os modelos de Mamdani, Sugeno e Tsukamoto.")

abas = st.tabs(["Variável linguística", "Modus ponens generalizado", "Exercício de Mamdani", "Mamdani, Sugeno e Tsukamoto"])

# ----------------------------------------------------------------------
with abas[0]:
    st.markdown(
        "Uma **variável linguística** assume valores linguísticos, e cada valor linguístico é um conjunto nebuloso. "
        "Exemplo: T(idade) = {novo, muito novo, não tão novo, meia-idade, não meia-idade, velho, muito velho, "
        "não tão velho, mais ou menos velho, extremamente velho}, com termos primários (novo, meia-idade, velho), "
        "negação (não) e modificadores (muito, mais ou menos, extremamente)."
    )
    c1, c2 = st.columns([1, 2])
    with c1:
        termo = st.selectbox("Termo primário", list(rac.IDADE), index=2)
        mod = st.selectbox("Modificador", list(rac.MODIFICADORES), index=1)
        idade = st.slider("Idade", 0, 100, 70)
        st.latex(r"\text{muito }A=A^2\qquad\text{mais ou menos }A=A^{0,5}")
        st.latex(r"\text{extremamente }A=A^8\qquad\text{não }A=1-A")
        st.caption("Concentração (A²) e dilatação (A^0,5), como em Jang, Sun e Mizutani. \"Extremamente\" aplica a "
                   "concentração três vezes.")
    x = np.linspace(0, 100, 1001)
    with c2:
        fig = ui.fig_base("Idade", 340, "idade (anos)")
        for i, t in enumerate(rac.IDADE):
            fig.add_trace(go.Scatter(x=x, y=mfmod.avaliar(*rac.IDADE[t], x), name=t,
                                     line=dict(color=ui.PALETA[i], width=2, dash="dot")))
        rotulo = termo if mod == "(nenhum)" else f"{mod} {termo}"
        mu = rac.termo_idade(termo, mod, x)
        fig.add_trace(go.Scatter(x=x, y=mu, name=rotulo, line=dict(color=ui.COR_DESTAQUE, width=3.5)))
        fig.add_vline(x=idade, line=dict(color=ui.COR_DESTAQUE, dash="dash"))
        st.plotly_chart(fig)
    g_base = float(mfmod.grau(*rac.IDADE[termo], idade))
    g_mod = float(rac.termo_idade(termo, mod, np.array([idade]))[0])
    m1, m2 = st.columns(2)
    m1.metric(f"μ_{termo}({idade})", explicacoes.num(g_base))
    m2.metric(f"μ_{rotulo}({idade})", explicacoes.num(g_mod))
    st.markdown("Uma **proposição nebulosa** atribui um valor linguístico a uma variável (\"a pressão é alta\"). A regra "
                "**SE x é A ENTÃO y é B** tem antecedente \"x é A\" e consequente \"y é B\" e é uma relação nebulosa:")
    st.latex(r"\mu_{A\to B}(x,y)=\mu_R(x,y)=f(\mu_A(x),\mu_B(y))")

# ----------------------------------------------------------------------
with abas[1]:
    st.markdown("Regra: **SE x é A ENTÃO y é B**. Fato: **x é A'**. Conclusão: **y é B'**, com A' próximo de A.")
    st.latex(r"B'=A'\circ(A\to B)\qquad \mu_{B'}(y)=\Big[\bigvee_x(\mu_{A'}(x)\wedge\mu_A(x))\Big]\wedge\mu_B(y)=w\wedge\mu_B(y)")
    c1, c2 = st.columns([1, 2.4])
    with c1:
        tipo_fato = st.radio("Fato", ["nebuloso (x é A')", "numérico (x = x₀)"])
        if tipo_fato.startswith("nebuloso"):
            centro = st.slider("Centro de A'", 0.0, 10.0, 5.5, 0.1)
            largura = st.slider("Largura de A'", 0.5, 4.0, 1.5, 0.1)
        else:
            centro = st.slider("x₀", 0.0, 10.0, 4.5, 0.1)
            largura = 0.0
    xs = np.linspace(0, 10, 2001)
    A = mfmod.avaliar("trimf", [1, 3.5, 6], xs)
    B = mfmod.avaliar("trimf", [3, 6, 9], xs)
    if largura > 0:
        A_l = mfmod.avaliar("trimf", [centro - largura, centro, centro + largura], xs)
    else:
        A_l = np.zeros_like(xs)
        A_l[int(np.argmin(np.abs(xs - centro)))] = 1.0
    r = rac.modus_ponens_continuo(xs, A, A_l, xs, B)
    with c2:
        fig = make_subplots(rows=1, cols=2, subplot_titles=("Entrada x", "Saída y"), horizontal_spacing=0.08)
        fig.add_trace(go.Scatter(x=xs, y=A, name="A", line=dict(color=ui.PALETA[0], width=3)), 1, 1)
        if largura > 0:
            fig.add_trace(go.Scatter(x=xs, y=A_l, name="A'", line=dict(color=ui.PALETA[1], width=3, dash="dot")), 1, 1)
        else:
            fig.add_trace(go.Scatter(x=[centro, centro], y=[0, 1], name="x₀", mode="lines",
                                     line=dict(color=ui.PALETA[1], width=3, dash="dot")), 1, 1)
        fig.add_trace(go.Scatter(x=xs, y=r["intersecao"], name="A' ∧ A", fill="tozeroy", fillcolor="rgba(17,24,39,0.35)",
                                 line=dict(color=ui.COR_DESTAQUE, width=1)), 1, 1)
        fig.add_trace(go.Scatter(x=xs, y=B, name="B", line=dict(color=ui.PALETA[2], width=3)), 1, 2)
        fig.add_trace(go.Scatter(x=xs, y=r["B_linha"], name="B'", fill="tozeroy", fillcolor="rgba(22,163,74,0.35)",
                                 line=dict(color=ui.PALETA[2], width=1)), 1, 2)
        for col in (1, 2):
            fig.add_hline(y=r["w"], line=dict(color=ui.PALETA[3], dash="dash"), row=1, col=col)
        fig.update_yaxes(range=[-0.03, 1.1])
        fig.update_layout(height=360, template="plotly_white", margin=dict(l=10, r=10, t=40, b=10),
                          legend=dict(orientation="h", yanchor="bottom", y=1.08, xanchor="right", x=1))
        st.plotly_chart(fig)
    st.metric("w (altura da interseção)", explicacoes.num(r["w"]))
    st.session_state["contexto_tutor"] = {"modus_ponens": True, "w": r["w"], "x_w": r["x_w"]}
    ui.explicacao(
        "modus_ponens",
        "Explique o modus ponens generalizado com estes conjuntos: como se obtém w e como B' é obtido a partir de B.",
        {"regra": "SE x é A ENTÃO y é B", "A": "trimf [1 3,5 6]", "B": "trimf [3 6 9]",
         "fato": f"A' = trimf [{centro - largura:g} {centro:g} {centro + largura:g}]" if largura else f"x = {centro:g}",
         "w": r["w"], "x_onde_w_ocorre": r["x_w"]},
        lambda: explicacoes.modus_ponens(r),
    )

# ----------------------------------------------------------------------
with abas[2]:
    E = rac.EXERCICIO
    st.markdown("**Exemplo com conjuntos discretos.** Regras: SE x é A1 ENTÃO y é B1 e SE x é A2 ENTÃO y é B2, com o fato x é A'. "
                "Encontre B' pelo mecanismo de inferência de Mamdani.")
    c1, c2 = st.columns([1.3, 1])
    with c1:
        dfx = st.data_editor(pd.DataFrame({"A1": E["A1"], "A2": E["A2"], "A'": E["A_linha"]}, index=E["x"]), key="ex_x")
        dfy = st.data_editor(pd.DataFrame({"B1": E["B1"], "B2": E["B2"]}, index=E["y"]), key="ex_y")
    A1, A2, Al = dfx["A1"].values, dfx["A2"].values, dfx["A'"].values
    B1, B2 = dfy["B1"].values, dfy["B2"].values
    passos, Bf = rac.mamdani_discreto([A1, A2], [B1, B2], Al)
    _, _, Brel = rac.mamdani_por_relacao([A1, A2], [B1, B2], Al)
    with c2:
        st.markdown(f"A1 = {rac.notacao(A1, E['x'])}  \nA2 = {rac.notacao(A2, E['x'])}  \n"
                    f"B1 = {rac.notacao(B1, E['y'])}  \nB2 = {rac.notacao(B2, E['y'])}  \nA' = {rac.notacao(Al, E['x'])}")
    st.markdown("##### Passo a passo")
    for i, p in enumerate(passos, 1):
        mins = ", ".join(f"min({explicacoes.num(a)}, {explicacoes.num(b)}) = {explicacoes.num(m)}"
                         for a, b, m in zip(Al, [A1, A2][i - 1], p["min_x"]))
        st.markdown(f"**Regra {i}.** {mins}. Então w{i} = **{explicacoes.num(p['w'])}** e "
                    f"B{i}' = min(w{i}, B{i}) = {rac.notacao(p['B_linha'], E['y'])}.")
    st.success(f"B' = B1' ∪ B2' = **{rac.notacao(Bf, E['y'])}**", icon=":material/check_circle:")
    st.caption(f"Pela composição de A' com a relação R = (A1 × B1) ∪ (A2 × B2) o resultado é o mesmo: "
               f"{rac.notacao(Brel, E['y'])}.")
    ui.explicacao(
        "exercicio_mamdani",
        "Explique a resolução do exercício de Mamdani com conjuntos discretos, passo a passo. O método é: para cada "
        "regra, w_i = máx_x [mín(μ_A'(x), μ_Ai(x))], depois B_i' = mín(w_i, μ_Bi(y)) e, por fim, B' = máx(B1', B2'). "
        "O resultado do exercício é o conjunto B' (não há defuzzificação aqui).",
        {"A1": list(A1), "A2": list(A2), "B1": list(B1), "B2": list(B2), "A_linha": list(Al),
         "minimos_regra_1": list(passos[0]["min_x"]), "minimos_regra_2": list(passos[1]["min_x"]),
         "w": [p["w"] for p in passos], "B1_linha": list(passos[0]["B_linha"]), "B2_linha": list(passos[1]["B_linha"]),
         "B_linha": list(Bf)},
        lambda: explicacoes.mamdani_discreto({"w": [p["w"] for p in passos], "B1": rac.notacao(passos[0]["B_linha"], E["y"]),
                                               "B2": rac.notacao(passos[1]["B_linha"], E["y"]), "B": rac.notacao(Bf, E["y"])}),
    )

# ----------------------------------------------------------------------
with abas[3]:
    st.markdown("Duas regras com dois antecedentes, **Se (X é A1) e (Y é B1) Então ...** e "
                "**Se (X é A2) e (Y é B2) Então ...**. Os três modelos usam os mesmos antecedentes e mudam o consequente.")
    cfg = {k: v for k, v in modelos.PADRAO.items()}
    c1, c2, c3 = st.columns([1, 1, 1.3])
    xv = c1.slider("X", 0.0, 10.0, 4.4, 0.1)
    yv = c2.slider("Y", 0.0, 10.0, 5.6, 0.1)
    conectivo = c3.radio("Conectivo \"e\"", ["min", "prod"], format_func={"min": "mínimo", "prod": "produto"}.get, horizontal=True)
    with st.expander("Consequentes de Sugeno (z = p·X + q·Y + r)"):
        s1, s2 = st.columns(2)
        p1 = s1.number_input("p1", value=0.2, step=0.1)
        q1 = s1.number_input("q1", value=0.1, step=0.1)
        r1 = s1.number_input("r1", value=0.5, step=0.5)
        p2 = s2.number_input("p2", value=0.6, step=0.1)
        q2 = s2.number_input("q2", value=0.3, step=0.1)
        r2 = s2.number_input("r2", value=1.0, step=0.5)
        cfg["sugeno"] = [(p1, q1, r1), (p2, q2, r2)]
    m = modelos.mamdani(xv, yv, cfg, conectivo)
    s = modelos.sugeno(xv, yv, cfg, conectivo)
    t = modelos.tsukamoto(xv, yv, cfg, conectivo)
    w1, w2 = m["w"]
    g = m["graus"]
    st.markdown(f"Graus: A1 = {explicacoes.num(g['A1'])}, B1 = {explicacoes.num(g['B1'])}, A2 = {explicacoes.num(g['A2'])}, "
                f"B2 = {explicacoes.num(g['B2'])}. Forças: **w1 = {explicacoes.num(w1)}** e **w2 = {explicacoes.num(w2)}**.")
    Z = modelos.Z
    c1, c2, c3 = st.columns(3)
    with c1:
        fig = ui.fig_base("Mamdani (linguístico)", 300, "z")
        fig.add_trace(go.Scatter(x=Z, y=m["C1"], name="C1", line=dict(color=ui.PALETA[0], dash="dot")))
        fig.add_trace(go.Scatter(x=Z, y=m["C2"], name="C2", line=dict(color=ui.PALETA[1], dash="dot")))
        fig.add_trace(go.Scatter(x=Z, y=m["agregado"], name="C'", fill="tozeroy", fillcolor="rgba(17,24,39,0.2)",
                                 line=dict(color=ui.COR_DESTAQUE, width=2.5)))
        if m["z"] is not None:
            fig.add_vline(x=m["z"], line=dict(color=ui.PALETA[3], width=3))
        st.plotly_chart(fig)
        st.metric("z (centro de gravidade)", explicacoes.num(m["z"]))
    with c2:
        fig = ui.fig_base("Sugeno (funcional)", 300, "z", "w")
        fig.add_trace(go.Bar(x=list(s["zi"]), y=[w1, w2], width=0.15, marker_color=[ui.PALETA[0], ui.PALETA[1]],
                             text=["z1", "z2"], textposition="outside", name="regras"))
        if s["z"] is not None:
            fig.add_vline(x=s["z"], line=dict(color=ui.PALETA[3], width=3))
        fig.update_xaxes(range=[0, 10])
        fig.update_yaxes(range=[0, 1.1])
        fig.update_layout(hovermode="closest")
        st.plotly_chart(fig)
        st.metric("z (média ponderada)", explicacoes.num(s["z"]))
    with c3:
        fig = ui.fig_base("Tsukamoto (monotônico)", 300, "z")
        fig.add_trace(go.Scatter(x=Z, y=t["T1"], name="C1 crescente", line=dict(color=ui.PALETA[0])))
        fig.add_trace(go.Scatter(x=Z, y=t["T2"], name="C2 decrescente", line=dict(color=ui.PALETA[1])))
        for zi, wi, cor in zip(t["zi"], (w1, w2), (ui.PALETA[0], ui.PALETA[1])):
            fig.add_trace(go.Scatter(x=[zi], y=[wi], mode="markers", marker=dict(size=11, color=cor), showlegend=False))
        if t["z"] is not None:
            fig.add_vline(x=t["z"], line=dict(color=ui.PALETA[3], width=3))
        st.plotly_chart(fig)
        st.metric("z (média ponderada)", explicacoes.num(t["z"]))
    st.latex(r"z=\frac{\sum_i z_i\,C(z_i)}{\sum_i C(z_i)}\ \ \text{(centro de gravidade)}\qquad "
             r"z=\frac{w_1 z_1+w_2 z_2}{w_1+w_2}\ \ \text{(Sugeno e Tsukamoto)}")
    ctx = {"x": xv, "y": yv, "conectivo": conectivo, "graus": g, "w": [w1, w2], "mamdani": m["z"],
           "sugeno_zi": list(s["zi"]), "sugeno": s["z"], "tsukamoto_zi": list(t["zi"]), "tsukamoto": t["z"]}
    st.session_state["contexto_tutor"] = ctx
    ui.explicacao(
        "modelos",
        "Compare como os modelos de Mamdani, Sugeno e Tsukamoto chegam à saída para estas entradas, destacando a "
        "diferença entre os consequentes e o cálculo da saída em cada um.",
        ctx,
        lambda: explicacoes.modelos(ctx),
    )
