import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import ui
from core import explicacoes
from core import mf as mfmod

st.title("2. Conjuntos nebulosos")
st.caption("Conjuntos ordinários e nebulosos, notação, funções de pertinência, propriedades e operadores.")


def faixa(rotulo, lo, hi, padrao, **kw):
    """Slider que tolera intervalo degenerado (lo == hi)."""
    if hi - lo < 1e-9:
        st.caption(f"{rotulo}: {lo:g}")
        return (lo, lo) if isinstance(padrao, tuple) else lo
    return st.slider(rotulo, float(lo), float(hi), padrao, **kw)


abas = st.tabs(["Ordinários x nebulosos", "Notação e exemplos", "Funções de pertinência", "Propriedades", "Operadores"])

# ----------------------------------------------------------------------
with abas[0]:
    st.markdown(
        "Em um conjunto ordinário os elementos são **membros** ou **não membros**, e a função característica vale 0 ou 1. "
        "O conjunto nebuloso generaliza a função característica com a função de pertinência, que assume valores em [0, 1]."
    )
    st.latex(r"\mu_A(x)=\begin{cases}0 & \text{se } x\notin A\\ 1 & \text{se } x\in A\end{cases}"
             r"\qquad\longrightarrow\qquad \mu_A: X\to[0,1]")
    EXEMPLOS = {
        "Pessoas altas": {"x": (1.4, 2.2, 1.78, 0.01), "un": "m", "crisp": (1.80, 2.2), "mf": ("trapmf", [1.6, 1.85, 2.2, 2.2])},
        "Números próximos de 10": {"x": (0.0, 20.0, 12.0, 0.1), "un": "", "crisp": (8.0, 12.0), "mf": ("trimf", [5, 10, 15])},
        "Temperatura média": {"x": (0.0, 50.0, 26.0, 0.5), "un": "°C", "crisp": (20.0, 30.0), "mf": ("trapmf", [15, 22, 28, 35])},
    }
    c1, c2 = st.columns([1, 2])
    with c1:
        nome = st.selectbox("Exemplo", list(EXEMPLOS))
        ex = EXEMPLOS[nome]
        lo, hi, padrao, passo = ex["x"]
        x0 = st.slider(f"Valor ({ex['un']})" if ex["un"] else "Valor", lo, hi, padrao, passo, key=f"x0_{nome}")
        st.caption(f"Conjunto ordinário: de {explicacoes.num(ex['crisp'][0])} a {explicacoes.num(ex['crisp'][1])}. "
                   f"Conjunto nebuloso: {mfmod.codigo_matlab(*ex['mf'])[4:-1]}.")
    x = np.linspace(lo, hi, 801)
    crisp = ((x >= ex["crisp"][0]) & (x <= ex["crisp"][1])).astype(float)
    mu = mfmod.avaliar(*ex["mf"], x)
    g_c = 1.0 if ex["crisp"][0] <= x0 <= ex["crisp"][1] else 0.0
    g_f = mfmod.grau(*ex["mf"], x0)
    with c2:
        fig = ui.fig_base(f"\"{nome}\"", 320, ex["un"] or "x")
        fig.add_trace(go.Scatter(x=x, y=crisp, name="função característica", line=dict(color=ui.PALETA[1], width=2.5, shape="hv")))
        fig.add_trace(go.Scatter(x=x, y=mu, name="função de pertinência", line=dict(color=ui.PALETA[0], width=3),
                                 fill="tozeroy", fillcolor="rgba(37,99,235,0.08)"))
        fig.add_vline(x=x0, line=dict(color=ui.COR_DESTAQUE, dash="dash"))
        st.plotly_chart(fig)
        m1, m2 = st.columns(2)
        m1.metric("Conjunto ordinário", "membro" if g_c else "não membro")
        m2.metric("Grau de pertinência", explicacoes.num(g_f))
    ui.explicacao(
        "ordinario",
        "Explique a diferença entre a função característica e a função de pertinência para este valor.",
        {"exemplo": nome, "x": x0, "unidade": ex["un"], "grau_pertinencia": g_f, "conjunto_ordinario": list(ex["crisp"]),
         "membro_do_ordinario": bool(g_c)},
        lambda: explicacoes.conjunto({"termo": nome.lower(), "x": x0, "unidade": ex["un"], "grau": g_f,
                                       "intervalo_classico": list(ex["crisp"])}),
    )

# ----------------------------------------------------------------------
with abas[1]:
    st.markdown("Na notação de conjuntos nebulosos, **o somatório e a integral não representam soma nem integral**. "
                "Eles apenas listam os pares grau/elemento.")
    st.latex(r"A=\sum_{x_i\in X}\mu_A(x_i)/x_i \qquad\qquad A=\int_X \mu_A(x)/x")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("##### Discreto: cidades próximas de Belo Horizonte")
        cidades = pd.DataFrame({"cidade": ["Fortaleza", "Brasília", "Vitória", "Varginha", "Contagem"],
                                "grau": [0.1, 0.3, 0.6, 0.8, 1.0]})
        editado = st.data_editor(cidades, num_rows="dynamic", key="cidades", hide_index=True,
                                 column_config={"grau": st.column_config.NumberColumn(min_value=0.0, max_value=1.0, step=0.05)})
        editado = editado.dropna()
        expr = " + ".join(f"{explicacoes.num(g)}/{c}" for c, g in zip(editado["cidade"], editado["grau"]))
        st.markdown(f"**A** = {expr}")
        fig = ui.fig_base("", 230, "", "μ")
        fig.add_trace(go.Bar(x=editado["cidade"], y=editado["grau"], marker_color=ui.PALETA[0]))
        fig.update_yaxes(range=[0, 1.05])
        st.plotly_chart(fig)
    with c2:
        st.markdown("##### Contínuo: idade próxima de 50")
        st.latex(r"A=\int_{\mathbb{R}^+}\frac{1}{1+\left(\frac{x-50}{10}\right)^4}\Big/x")
        idade = st.slider("Idade", 0, 100, 58)
        xi = np.linspace(0, 100, 501)
        mi = 1 / (1 + ((xi - 50) / 10) ** 4)
        fig = ui.fig_base("", 260, "idade (anos)")
        fig.add_trace(go.Scatter(x=xi, y=mi, line=dict(color=ui.PALETA[0], width=3), name="μ"))
        g = 1 / (1 + ((idade - 50) / 10) ** 4)
        fig.add_trace(go.Scatter(x=[idade], y=[g], mode="markers+text", text=[explicacoes.num(g)], textposition="top right",
                                 marker=dict(size=11, color=ui.PALETA[1]), name=f"μ({idade})"))
        fig.update_layout(hovermode="closest")
        st.plotly_chart(fig)
        st.caption("Essa expressão é uma sino generalizada: gbellmf(x, [10 2 50]).")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("##### Universo discreto: número de filhos")
        st.caption("X = {0, 1, 2, 3, 4, 5, 6}, A = {(0, .1), (1, .3), (2, .7), (3, 1), (4, .6), (5, .2), (6, .1)}")
        xs = list(range(7))
        gs = [0.1, 0.3, 0.7, 1.0, 0.6, 0.2, 0.1]
        fig = ui.fig_base("", 240, "número de filhos")
        fig.add_trace(go.Scatter(x=xs, y=gs, mode="markers", marker=dict(size=12, color=ui.PALETA[3]), name="μ"))
        for xx, gg in zip(xs, gs):
            fig.add_shape(type="line", x0=xx, x1=xx, y0=0, y1=gg, line=dict(color=ui.PALETA[3], width=3))
        fig.update_layout(hovermode="closest", showlegend=False)
        st.plotly_chart(fig)
    with c2:
        st.markdown("##### Dependência de contexto: números próximos de 2")
        xs = np.linspace(0, 4, 401)
        fig = ui.fig_base("", 240, "x")
        formas = [("trimf", [1, 2, 3]), ("gbellmf", [0.3, 2, 2]), ("gaussmf", [0.35, 2]), ("trapmf", [1, 1.8, 2.2, 3])]
        for i, (t, p) in enumerate(formas):
            fig.add_trace(go.Scatter(x=xs, y=mfmod.avaliar(t, p, xs), name=mfmod.codigo_matlab(t, p)[4:-1],
                                     line=dict(color=ui.PALETA[i], width=2.5)))
        st.plotly_chart(fig)
        st.caption("O mesmo conceito admite funções diferentes, conforme o contexto da aplicação.")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("##### Partição nebulosa x clássica")
        xs = np.linspace(0, 40, 801)
        termos = ["muito baixa", "baixa", "média", "alta", "muito alta"]
        fig = ui.fig_base("Temperatura", 260, "°C")
        centros = [4, 12, 20, 28, 36]
        for i, (t, c) in enumerate(zip(termos, centros)):
            if i == 0:
                p = ("trapmf", [0, 0, 4, 10])
            elif i == 4:
                p = ("trapmf", [30, 36, 40, 40])
            else:
                p = ("trapmf", [c - 6, c - 2, c + 2, c + 6])
            fig.add_trace(go.Scatter(x=xs, y=mfmod.avaliar(*p, xs), name=t, line=dict(color=ui.PALETA[i], width=2.5)))
            fig.add_shape(type="line", x0=c - 4, x1=c + 4, y0=-0.08, y1=-0.08, line=dict(color=ui.PALETA[i], width=6))
        fig.update_yaxes(range=[-0.15, 1.1])
        st.plotly_chart(fig)
        st.caption("Curvas: partição nebulosa, com termos que se sobrepõem. Barras embaixo: partição clássica, com fronteiras rígidas.")
    with c2:
        st.markdown("##### Singleton: igual a 10")
        fig = ui.fig_base("", 260, "x")
        fig.add_shape(type="line", x0=10, x1=10, y0=0, y1=1, line=dict(color=ui.PALETA[2], width=6))
        fig.add_trace(go.Scatter(x=[0, 20], y=[0, 0], line=dict(color=ui.PALETA[2], width=2), showlegend=False))
        fig.update_xaxes(range=[0, 20])
        fig.update_yaxes(range=[-0.05, 1.1])
        st.plotly_chart(fig)
        st.caption("Conjunto cujo suporte é um único ponto em X, com valor de pertinência igual a 1.")

# ----------------------------------------------------------------------
with abas[2]:
    c1, c2 = st.columns([1, 2])
    with c1:
        tipo = st.selectbox("Função (Fuzzy Logic Toolbox)", list(mfmod.TIPOS),
                            format_func=lambda k: f"{k} · {mfmod.TIPOS[k]['nome']}")
        st.latex(mfmod.TIPOS[tipo]["latex"])
        if tipo == "trimf":
            ac = st.slider("a e c", 0.0, 10.0, (3.0, 5.0), 0.1, key="tri_ac")
            b = faixa("b", ac[0], ac[1], (ac[0] + ac[1]) / 2)
            params = [ac[0], b, ac[1]]
        elif tipo == "trapmf":
            ad = st.slider("a e d", 0.0, 10.0, (2.0, 9.0), 0.1)
            bc = faixa("b e c", ad[0], ad[1], (min(ad[0] + 1, ad[1]), max(ad[1] - 2, ad[0])))
            params = [ad[0], bc[0], bc[1], ad[1]]
        elif tipo == "gaussmf":
            params = [st.slider("σ", 0.1, 4.0, 1.0, 0.1), st.slider("c", 0.0, 10.0, 5.0, 0.1)]
        elif tipo == "gbellmf":
            params = [st.slider("a", 0.2, 5.0, 2.0, 0.1), st.slider("b", 0.5, 10.0, 4.0, 0.5), st.slider("c", 0.0, 10.0, 5.0, 0.1)]
        else:
            params = [st.slider("a (inclinação)", -8.0, 8.0, 2.0, 0.5), st.slider("c (centro)", 0.0, 10.0, 5.0, 0.1)]
        st.code(f"x = (0:0.1:10)';\n{mfmod.codigo_matlab(tipo, params)}\nplot(x, y);", language="matlab")
        x0 = st.slider("Valor de entrada x", 0.0, 10.0, 4.5, 0.05, key="fp_x")
    x = np.linspace(0, 10, 2001)
    mu = mfmod.avaliar(tipo, params, x)
    g = mfmod.grau(tipo, params, x0)
    with c2:
        fig = ui.fig_base(f"{tipo}(x, [{' '.join(f'{p:g}' for p in params)}])", 380, "x")
        fig.add_trace(go.Scatter(x=x, y=mu, name="μ(x)", line=dict(color=ui.PALETA[0], width=3), fill="tozeroy",
                                 fillcolor="rgba(37,99,235,0.08)"))
        fig.add_vline(x=x0, line=dict(color=ui.COR_DESTAQUE, dash="dash"))
        fig.add_trace(go.Scatter(x=[x0], y=[g], mode="markers", marker=dict(size=12, color=ui.COR_DESTAQUE), name=f"μ({x0:g})"))
        fig.update_yaxes(range=[-0.05, 1.1])
        st.plotly_chart(fig)
        st.metric(f"μ({explicacoes.num(x0)})", explicacoes.num(g))
    ui.explicacao(
        "funcao",
        "Explique a função de pertinência escolhida, o papel de cada parâmetro (na notação do MATLAB) e o grau obtido para x.",
        {"funcao": tipo, "parametros_matlab": params, "x": x0, "grau": g},
        lambda: explicacoes.conjunto({"termo": f"{tipo}(x, {params})", "x": x0, "grau": g, "suporte": mfmod.suporte(x, mu)}),
    )

# ----------------------------------------------------------------------
with abas[3]:
    st.markdown("##### Suporte, α-corte e convexidade")
    c1, c2 = st.columns([1, 2])
    with c1:
        forma = st.radio("Conjunto", ["Convexo (trimf)", "Não convexo (união de dois triângulos)"], key="forma_conv")
        alfa = st.slider("Nível α", 0.05, 1.0, 0.5, 0.05)
    x = np.linspace(0, 10, 2001)
    if forma.startswith("Convexo"):
        mu = mfmod.avaliar("trimf", [2, 4, 7], x)
    else:
        mu = np.fmax(mfmod.avaliar("trimf", [1, 3, 5], x), 0.8 * mfmod.avaliar("trimf", [5, 7, 9], x))
    cortes = mfmod.alfa_corte(x, mu, alfa)
    sup = mfmod.suporte(x, mu)
    convexo = mfmod.eh_convexo(x, mu)
    with c2:
        fig = ui.fig_base("", 320, "x")
        fig.add_trace(go.Scatter(x=x, y=mu, name="μ_A(x)", line=dict(color=ui.PALETA[0], width=3)))
        fig.add_hline(y=alfa, line=dict(color=ui.PALETA[3], dash="dot"), annotation_text=f"α = {explicacoes.num(alfa)}")
        for i, (lo, hi) in enumerate(cortes):
            fig.add_trace(go.Scatter(x=[lo, hi], y=[0.0, 0.0], mode="lines", line=dict(color=ui.PALETA[3], width=10),
                                     name="α-corte" if i == 0 else None, showlegend=i == 0))
        fig.update_yaxes(range=[-0.05, 1.1])
        st.plotly_chart(fig)
    m = st.columns(3)
    m[0].metric("Suporte", f"{explicacoes.num(sup[0], 1)} a {explicacoes.num(sup[1], 1)}" if sup else "vazio")
    m[1].metric("α-corte", " e ".join(f"{explicacoes.num(a, 1)} a {explicacoes.num(b, 1)}" for a, b in cortes) or "vazio")
    m[2].metric("Convexo?", "sim" if convexo else "não")
    st.latex(r"\mu_A(\lambda x_1+(1-\lambda)x_2)\ge\min(\mu_A(x_1),\mu_A(x_2))")
    st.caption("Um conjunto nebuloso é convexo se todos os seus α-cortes forem convexos (um único intervalo).")
    ui.explicacao(
        "propriedades",
        "Explique o suporte, o α-corte mostrado e por que o conjunto é ou não é convexo.",
        {"conjunto": forma, "definicao": "trimf [2 4 7]" if forma.startswith("Convexo")
         else "máximo entre trimf [1 3 5] e 0,8 × trimf [5 7 9]", "alfa": alfa, "alfa_corte": cortes,
         "suporte": sup, "convexo": convexo},
        lambda: explicacoes.conjunto({"termo": "A", "x": float(x[int(np.argmax(mu))]), "grau": float(mu.max()),
                                       "suporte": sup, "alfa": alfa, "alfa_corte": cortes, "convexo": convexo}),
    )

    st.markdown("##### Subconjunto")
    st.latex(r"A\subseteq B\iff\mu_A(x)\le\mu_B(x)\quad\forall x")
    c1, c2 = st.columns([1, 2])
    with c1:
        ca = st.slider("Pico de A", 1.0, 9.0, 5.0, 0.1)
        la = st.slider("Meia largura de A", 0.5, 3.0, 2.0, 0.1)
    A = mfmod.avaliar("trimf", [ca - la, ca, ca + la], x)
    B = mfmod.avaliar("trapmf", [1, 3, 7, 9], x)
    viola = A > B + 1e-9
    contido = not bool(viola.any())
    with c2:
        fig = ui.fig_base("", 280, "x")
        fig.add_trace(go.Scatter(x=x, y=B, name="B = trapmf [1 3 7 9]", line=dict(color="#d946ef", width=3)))
        fig.add_trace(go.Scatter(x=x, y=A, name=f"A = trimf [{ca - la:g} {ca:g} {ca + la:g}]",
                                 line=dict(color="#eab308", width=3)))
        if not contido:
            fig.add_trace(go.Scatter(x=x, y=np.where(viola, A, np.nan), name="μ_A > μ_B", mode="lines",
                                     line=dict(color=ui.PALETA[1], width=6)))
        fig.update_yaxes(range=[-0.05, 1.1])
        st.plotly_chart(fig)
    st.metric("A ⊆ B?", "sim" if contido else "não")


# ----------------------------------------------------------------------
def faixa_axiomas(ok: dict) -> str:
    """{'t1': True, ...} -> 't1 a t5' (ou a lista, quando não começa em 1 ou tem lacunas)."""
    chaves = [k for k, v in ok.items() if v]
    if not chaves:
        return "nenhum"
    nums = [int(k[1:]) for k in chaves]
    if len(nums) > 1 and nums == list(range(1, len(nums) + 1)):
        return f"{chaves[0][0]}1 a {chaves[-1]}"
    return ", ".join(chaves)


def aba_norma(tipo: str):
    """Interseção (t-normas) ou união (s-normas): superfície T(a, b) ou S(a, b) e gráfico em x."""
    normas = mfmod.T_NORMAS if tipo == "t" else mfmod.S_NORMAS
    verificar = mfmod.verificar_tnorma if tipo == "t" else mfmod.verificar_snorma
    letra = "T" if tipo == "t" else "S"
    c1, c2, c3 = st.columns([1, 1.25, 1.35])
    with c1:
        nome = st.radio("t-norma" if tipo == "t" else "s-norma", list(normas), key=f"norma_{tipo}")
        st.latex(normas[nome]["latex"])
        todos = st.toggle("Comparar os quatro operadores", key=f"todos_{tipo}")
    f = normas[nome]["f"]
    with c2:
        g = np.linspace(0, 1, 41)
        Ga, Gb = np.meshgrid(g, g)
        fig = go.Figure(go.Surface(x=g, y=g, z=f(Ga, Gb), colorscale="Jet", showscale=False))
        fig.update_layout(height=330, margin=dict(l=0, r=0, t=10, b=0),
                          scene=dict(xaxis_title="a", yaxis_title="b", zaxis_title=f"{letra}(a,b)", **ui.CENA_3D))
        st.plotly_chart(fig, key=f"sup_{tipo}")
    x = np.linspace(0, 8, 1601)
    A = mfmod.avaliar("trimf", [1, 3, 6], x)
    B = mfmod.avaliar("trimf", [2.5, 5, 7], x)
    with c3:
        fig = ui.fig_base("A = trimf [1 3 6], B = trimf [2.5 5 7]", 330, "x")
        fig.add_trace(go.Scatter(x=x, y=A, name="A", line=dict(color=ui.PALETA[1], dash="dot")))
        fig.add_trace(go.Scatter(x=x, y=B, name="B", line=dict(color=ui.PALETA[0], dash="dot")))
        if todos:
            for i, (n2, info) in enumerate(normas.items()):
                fig.add_trace(go.Scatter(x=x, y=info["f"](A, B), name=n2,
                                         line=dict(color=[ui.COR_DESTAQUE, ui.PALETA[2], ui.PALETA[3], ui.PALETA[4]][i],
                                                   width=3 if n2 == nome else 2)))
        else:
            fig.add_trace(go.Scatter(x=x, y=f(A, B), name=f"{letra}(A, B)", line=dict(color=ui.COR_DESTAQUE, width=3)))
        fig.update_yaxes(range=[-0.03, 1.1])
        st.plotly_chart(fig, key=f"x_{tipo}")
    linhas = []
    ax = {}
    for n2, info in normas.items():
        ax[n2] = verificar(info["f"])
        calc = faixa_axiomas(ax[n2])
        esperado = info["axiomas_ref"].replace("-", " a ")
        linhas.append({"operador": n2, "verificação numérica": calc, "esperado": esperado, "confere": calc == esperado})
    st.markdown(f"**Axiomas {tipo}1 a {tipo}6** ({'t5 e t6' if tipo == 't' else 's5 e s6'} são opcionais. "
                f"Uma {'t-norma' if tipo == 't' else 's-norma'} atende {tipo}1 a {tipo}4.)")
    st.dataframe(pd.DataFrame(linhas), hide_index=True, column_config={"confere": st.column_config.CheckboxColumn()})
    return nome, ax[nome]


with abas[4]:
    st.markdown("Os operadores de Zadeh (complemento 1 − a, união pelo máximo e interseção pelo mínimo) **não são os únicos "
                "possíveis**. Operadores de interseção são **t-normas** e operadores de união são **t-conormas (s-normas)**. "
                "Em cada aba, escolha um operador e veja o efeito sobre funções de pertinência.")
    sub = st.tabs(["Complemento", "Interseção (t-normas)", "União (s-normas)", "Leis de De Morgan"])

    with sub[0]:
        cols = st.columns(3)
        for col, (n, info) in zip(cols, mfmod.COMPLEMENTOS.items()):
            col.markdown(f"**{n}**")
            col.latex(info["latex"])
        FUNCOES_A = {"trimf [1 3 6]": ("trimf", [1, 3, 6]), "gaussmf [1 4]": ("gaussmf", [1, 4]),
                     "trapmf [1 2 4 6]": ("trapmf", [1, 2, 4, 6])}
        c1, c2, c3 = st.columns([1, 1.35, 1.35])
        with c1:
            fa = st.selectbox("Função de pertinência", list(FUNCOES_A))
            _, lo, hi, padrao = mfmod.COMPLEMENTOS["Sugeno"]["parametro"]
            par_s = st.slider("s (Sugeno)", lo, hi, padrao, 0.05)
            _, lo, hi, padrao = mfmod.COMPLEMENTOS["Yager"]["parametro"]
            par_w = st.slider("w (Yager)", lo, hi, padrao, 0.05)
            familias = st.toggle("Mostrar famílias de curvas", value=False,
                                 help="Sugeno com s = −0,95, −0,7, 0, 2 e 20 e Yager com w = 0,4, 0,7, 1, 1,5 e 3.")
        pars = {"Zadeh": 0.0, "Sugeno": par_s, "Yager": par_w}
        cores = {"Zadeh": ui.PALETA[5], "Sugeno": ui.PALETA[4], "Yager": ui.PALETA[2]}
        x = np.linspace(0, 8, 1601)
        A = mfmod.avaliar(*FUNCOES_A[fa], x)
        with c2:
            fig = ui.fig_base("Em relação a x", 330, "x")
            fig.add_trace(go.Scatter(x=x, y=A, name="μ_A(x)", line=dict(color=ui.COR_DESTAQUE, width=3)))
            for n, p_ in pars.items():
                rot = n if n == "Zadeh" else f"{n} ({'s' if n == 'Sugeno' else 'w'} = {explicacoes.num(p_)})"
                fig.add_trace(go.Scatter(x=x, y=mfmod.complemento(n, A, p_), name=rot, line=dict(color=cores[n], width=2.5)))
            fig.update_yaxes(range=[-0.03, 1.1])
            fig.update_layout(legend=dict(orientation="h", x=0, xanchor="left", y=-0.25, yanchor="top"),
                              margin=dict(b=70))
            st.plotly_chart(fig)
        with c3:
            a = np.linspace(0, 1, 501)
            fig = ui.fig_base("Em relação à função escolhida", 330, "a = μ_A(x)", "N(a)")
            if familias:
                for n, valores in (("Sugeno", [-0.95, -0.7, 0, 2, 20]), ("Yager", [0.4, 0.7, 1, 1.5, 3])):
                    for v in valores:
                        fig.add_trace(go.Scatter(x=a, y=mfmod.complemento(n, a, v), showlegend=False, hoverinfo="skip",
                                                 line=dict(color=cores[n], width=1, dash="dot")))
            for n, p_ in pars.items():
                fig.add_trace(go.Scatter(x=a, y=mfmod.complemento(n, a, p_), name=n, line=dict(color=cores[n], width=3)))
            fig.update_layout(hovermode="closest", margin=dict(b=70),
                              legend=dict(orientation="h", x=0, xanchor="left", y=-0.25, yanchor="top"))
            st.plotly_chart(fig)
        ax_n = {n: mfmod.verificar_complemento(lambda v, n=n: mfmod.complemento(n, v, pars[n])) for n in pars}
        st.dataframe(pd.DataFrame({n: [ax_n[n][k] for k in ("n1", "n2", "n3", "n4")] for n in pars},
                                  index=["n1", "n2", "n3 (opcional)", "n4 (opcional)"]),
                     column_config={n: st.column_config.CheckboxColumn() for n in pars})
        st.info(f"Com o complemento de Zadeh, A ∪ Ā tem valor mínimo {explicacoes.num(float(np.fmax(A, 1 - A).min()))} e "
                f"A ∩ Ā tem valor máximo {explicacoes.num(float(np.fmin(A, 1 - A).max()))}. A lei do terceiro excluído e a "
                "da contradição não valem para conjuntos nebulosos.", icon=":material/lightbulb:")
        ctx_n = {"funcao": fa, "s": par_s, "w": par_w, "axiomas": ax_n}
        ui.explicacao(
            "complementos",
            "Explique os complementos de Zadeh, Sugeno e Yager com estes parâmetros: como cada curva se compara com a "
            "de Zadeh e quais axiomas a verificação numérica confirmou.",
            ctx_n,
            lambda: explicacoes.complementos(ctx_n),
        )

    with sub[1]:
        nome_t, ax_t = aba_norma("t")
        ui.explicacao(
            "tnorma",
            "Explique a t-norma escolhida, o formato da interseção no gráfico em x e quais axiomas ela atende.",
            {"t_norma": nome_t, "axiomas": ax_t, "A": "trimf [1 3 6]", "B": "trimf [2.5 5 7]",
             "axiomas_esperados": mfmod.T_NORMAS[nome_t]["axiomas_ref"]},
            lambda: explicacoes.norma({"tipo": "t", "nome": nome_t, "axiomas": ax_t}),
        )

    with sub[2]:
        nome_s, ax_s = aba_norma("s")
        ui.explicacao(
            "snorma",
            "Explique a s-norma escolhida, o formato da união no gráfico em x e quais axiomas ela atende.",
            {"s_norma": nome_s, "axiomas": ax_s, "A": "trimf [1 3 6]", "B": "trimf [2.5 5 7]",
             "axiomas_esperados": mfmod.S_NORMAS[nome_s]["axiomas_ref"]},
            lambda: explicacoes.norma({"tipo": "s", "nome": nome_s, "axiomas": ax_s}),
        )

    with sub[3]:
        st.markdown("Uma t-norma T e uma s-norma S são duais em relação ao complemento nebuloso N se e somente se")
        st.latex(r"T(a,b)=N(S(N(a),N(b)))\qquad S(a,b)=N(T(N(a),N(b)))")
        N = lambda v: mfmod.complemento("Zadeh", v)  # noqa: E731
        matriz = pd.DataFrame(
            {ns: [mfmod.verificar_de_morgan(mfmod.T_NORMAS[nt]["f"], mfmod.S_NORMAS[ns]["f"], N) for nt in mfmod.T_NORMAS]
             for ns in mfmod.S_NORMAS},
            index=list(mfmod.T_NORMAS))
        st.markdown("**Verificação numérica com o complemento de Zadeh** (linhas: t-normas, colunas: s-normas)")
        st.dataframe(matriz, column_config={c: st.column_config.CheckboxColumn() for c in matriz.columns})
        with st.expander("Demonstração: produto e soma probabilística são duais"):
            st.latex(r"N(S(N(a),N(b)))=1-\left[(1-a)+(1-b)-(1-a)(1-b)\right]")
            st.latex(r"=1-\left[1-ab\right]=ab=T(a,b)")
        pares = [(nt, ns) for nt in matriz.index for ns in matriz.columns if matriz.loc[nt, ns]]
        ui.explicacao(
            "de_morgan",
            "Explique as leis de De Morgan para t-normas e s-normas e quais pares são duais segundo a verificação.",
            {"pares_duais": pares, "complemento": "Zadeh"},
            lambda: explicacoes.de_morgan({"pares": pares}),
        )
