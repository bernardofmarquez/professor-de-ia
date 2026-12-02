import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from core import explicacoes
from core import mf as mfmod
from core import relacoes as rel

st.title("3. Relações nebulosas")
st.caption("Relação binária, relação nebulosa e composição de relações.")

aba1, aba2 = st.tabs(["Relação nebulosa", "Composição"])

with aba1:
    st.markdown(
        "Uma relação binária ordinária R(U, V) é um subconjunto do produto cartesiano U × V, e o par pertence ou não "
        "à relação. Uma **relação nebulosa** é um conjunto nebuloso definido em U × V e representa o grau de associação "
        "entre os elementos, como \"x é próximo de y\" ou \"x é muito maior que y\"."
    )
    c1, c2 = st.columns([1.3, 1])
    with c1:
        st.markdown("##### \"x é próximo de y\"")
        st.latex(r"\mu_R(x,y)=\max\{(5-|x-y|)/5,\ 0\}")
        v = np.linspace(0, 10, 81)
        X, Y = np.meshgrid(v, v)
        fig = go.Figure(go.Surface(x=v, y=v, z=rel.proximo(X, Y), colorscale="Jet", showscale=False))
        fig.update_layout(height=420, margin=dict(l=0, r=0, t=10, b=0),
                          scene=dict(xaxis_title="x", yaxis_title="y", zaxis_title="μ_R", aspectmode="cube",
                                     camera=dict(eye=dict(x=2.1, y=0.5, z=1.2))))
        grafico = st.container()
        cx, cy = st.columns(2)
        xv = cx.slider("x", 0.0, 10.0, 4.0, 0.5)
        yv = cy.slider("y", 0.0, 10.0, 6.0, 0.5)
        fig.add_trace(go.Scatter3d(x=[xv], y=[yv], z=[float(rel.proximo(xv, yv))], mode="markers",
                                   marker=dict(size=7, color="black"), name="(x, y)", showlegend=False))
        grafico.plotly_chart(fig)
        st.metric(f"μ_R({explicacoes.num(xv)}, {explicacoes.num(yv)})", explicacoes.num(float(rel.proximo(xv, yv))))
    with c2:
        st.markdown("##### \"x é muito maior que y\"")
        st.caption("U = V = {10, 40, 80, 100, 300} (linhas: x, colunas: y)")
        df = pd.DataFrame(rel.MUITO_MAIOR, index=[f"x = {u}" for u in rel.MUITO_MAIOR_U],
                          columns=[f"y = {u}" for u in rel.MUITO_MAIOR_U])
        st.dataframe(df.style.format("{:.1f}").background_gradient(cmap="Blues", vmin=0, vmax=1))
        st.markdown("União, interseção e complemento também valem para relações nebulosas:")
        st.latex(r"\mu_{R\cap S}(x,y)=\mu_R(x,y)\wedge\mu_S(x,y)")
        st.latex(r"\mu_{R\cup S}(x,y)=\mu_R(x,y)\vee\mu_S(x,y)")
        st.caption("∧ = t-norma, ∨ = s-norma")

with aba2:
    st.markdown("Na composição R∘S, o elemento (x, z) é o máximo, ao longo de y, da combinação de μ_R(x, y) com μ_S(y, z).")
    st.latex(r"\text{max-min: }\mu_{R\circ S}(x,z)=\bigvee_y[\mu_R(x,y)\wedge\mu_S(y,z)]\qquad"
             r"\text{max-produto: }\bigvee_y[\mu_R(x,y)\,\mu_S(y,z)]\qquad\text{max-estrela: }\bigvee_y[\mu_R(x,y)*\mu_S(y,z)]")
    st.markdown("**Exemplo.** X = {1, 2, 3}, Y = {1, 4, 9}, Z = {1, 16, 81}. As tabelas podem ser editadas.")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("μ_R1(x, y), linhas x e colunas y")
        r1 = st.data_editor(pd.DataFrame(rel.EXERCICIO_R1, index=[f"x={v}" for v in rel.EXERCICIO_X],
                                         columns=[f"y={v}" for v in rel.EXERCICIO_Y]), key="r1")
    with c2:
        st.markdown("μ_R2(y, z), linhas y e colunas z")
        r2_ini = pd.DataFrame(np.nan_to_num(rel.EXERCICIO_R2, nan=0.0), index=[f"y={v}" for v in rel.EXERCICIO_Y],
                              columns=[f"z={v}" for v in rel.EXERCICIO_Z])
        r2 = st.data_editor(r2_ini, key="r2")
    c1, c2, c3 = st.columns(3)
    tipo = c1.radio("Composição", ["max-min", "max-produto", "max-estrela"], horizontal=True)
    tnorma = "Mínimo"
    if tipo == "max-estrela":
        tnorma = c2.selectbox("t-norma *", list(mfmod.T_NORMAS), index=2)
    R1, R2 = r1.values.astype(float), r2.values.astype(float)
    comp = rel.compor(R1, R2, tipo, tnorma)
    c1, c2 = st.columns([1, 1.2])
    with c1:
        st.markdown(f"**μ_R1∘R2(x, z)** ({tipo})")
        st.dataframe(pd.DataFrame(comp, index=[f"x={v}" for v in rel.EXERCICIO_X], columns=[f"z={v}" for v in rel.EXERCICIO_Z])
                     .style.format("{:.3g}").background_gradient(cmap="Blues", vmin=0, vmax=1))
    with c2:
        sx = st.selectbox("Elemento para ver a conta: x", rel.EXERCICIO_X, index=0)
        sz = st.selectbox("z", rel.EXERCICIO_Z, index=0)
        i, k = rel.EXERCICIO_X.index(sx), rel.EXERCICIO_Z.index(sz)
        termos, valor = rel.detalhe(R1, R2, i, k, tipo, tnorma)
        def conta(a, b):
            if tipo == "max-produto":
                return f"{explicacoes.num(a)} · {explicacoes.num(b)}"
            return f"{'min' if tipo == 'max-min' else 'T'}({explicacoes.num(a)}, {explicacoes.num(b)})"

        linhas = [f"y = {y}: {conta(a, b)} = {explicacoes.num(c)}" for y, (a, b, c) in zip(rel.EXERCICIO_Y, termos)]
        st.code("\n".join(linhas) + f"\nmáximo = {explicacoes.num(valor)}", language=None)
    st.session_state["contexto_tutor"] = {"composicao": tipo, "x": sx, "z": sz, "termos": termos, "valor": valor}
    ui.explicacao(
        "composicao",
        "Explique como foi calculado o elemento escolhido da composição e o significado da composição de relações.",
        {"tipo": tipo, "t_norma": tnorma, "x": sx, "z": sz, "termos_ao_longo_de_y": termos, "resultado": valor},
        lambda: explicacoes.composicao({"tipo": tipo, "x": sx, "z": sz, "termos": termos, "valor": valor}),
    )
