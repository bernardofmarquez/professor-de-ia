import json

import numpy as np
import plotly.graph_objects as go
import streamlit as st

import ui
from core import aproximacao, explicacoes
from core.biblioteca import SISTEMAS
from core.motor import DEFUZZ, IMPLICACAO, SistemaFuzzy, resolver_skfuzzy

st.title("5. Sistemas de inferência")
st.caption("Sistemas de Mamdani passo a passo: fuzzificação, ativação das regras, implicação, agregação e defuzzificação.")

aba1, aba2 = st.tabs(["Aplicações passo a passo", "Aproximação de y = x²"])

with aba1:
    opcoes = dict(SISTEMAS)
    if "sistema_gerado" in st.session_state:
        opcoes = {"gerado": st.session_state["sistema_gerado"], **opcoes}
    escolha = st.selectbox("Sistema", list(opcoes),
                           format_func=lambda k: ("Gerado pela IA: " if k == "gerado" else "") + opcoes[k]["nome"],
                           key="inf_sistema")
    spec = json.loads(json.dumps(opcoes[escolha]))
    st.markdown(spec.get("descricao", ""))

    c1, c2, c3 = st.columns(3)
    defuzz = c1.radio("Defuzzificação", list(DEFUZZ), format_func=lambda k: DEFUZZ[k][1], horizontal=True)
    op_e = c2.radio("Conectivo \"e\" (t-norma)", ["min", "prod"], format_func={"min": "Mínimo", "prod": "Produto"}.get,
                    horizontal=True)
    op_imp = c3.radio("Implicação", ["min", "prod"], format_func=IMPLICACAO.get, horizontal=True)
    spec["config"] = {"e": op_e, "implicacao": op_imp, "agregacao": "max", "defuzz": defuzz}
    sis = SistemaFuzzy(spec)

    st.markdown("##### Entradas")
    valores = {}
    cols = st.columns(len(sis.entradas))
    for col, e in zip(cols, sis.entradas):
        lo, hi = map(float, e["universo"])
        with col:
            valores[e["nome"]] = st.slider(f"{e['nome']} ({e.get('unidade', '')})", lo, hi, lo + 0.62 * (hi - lo),
                                           (hi - lo) / 200, key=f"inf_{escolha}_{e['nome']}")
    res = sis.inferir(valores, defuzz=defuzz)

    st.markdown("##### 1. Fuzzificação")
    cols = st.columns(len(sis.entradas))
    for col, e in zip(cols, sis.entradas):
        with col:
            st.plotly_chart(ui.fig_variavel(e, valores[e["nome"]], res["graus"][e["nome"]]), key=f"fz_{e['nome']}")

    st.markdown("##### 2. Ativação das regras")
    forcas = [a["forca"] for a in res["ativacoes"]]
    st.dataframe(ui.tabela_regras(sis, forcas), hide_index=True,
                 column_config={"força": st.column_config.ProgressColumn("força de disparo", min_value=0.0, max_value=1.0,
                                                                         format="%.2f")},
                 height=min(38 * (len(forcas) + 1), 420))
    st.caption(f"Força = {'mínimo' if op_e == 'min' else 'produto'} dos graus dos antecedentes. "
               f"{sum(f > 1e-6 for f in forcas)} de {len(forcas)} regras dispararam.")

    col_g, col_r = st.columns([2, 1])
    with col_g:
        st.markdown("##### 3. Implicação e agregação · 4. Defuzzificação")
        fig = ui.fig_base("", 360, f"{sis.saida['nome']} ({sis.saida.get('unidade', '')})")
        cores = {t["nome"]: ui.PALETA[i % len(ui.PALETA)] for i, t in enumerate(sis.saida["termos"])}
        for nome, mu in sis.mf_saida.items():
            fig.add_trace(go.Scatter(x=sis.x_saida, y=mu, name=nome, line=dict(color=cores[nome], dash="dot", width=1.5)))
        for a, rec in zip(res["ativacoes"], res["recortes"]):
            if a["forca"] > 1e-6:
                fig.add_trace(go.Scatter(x=sis.x_saida, y=rec, showlegend=False, hoverinfo="skip",
                                         line=dict(color=cores[a["consequente"]], width=1)))
        fig.add_trace(go.Scatter(x=sis.x_saida, y=res["agregado"], name="agregado", line=dict(color=ui.COR_DESTAQUE, width=3),
                                 fill="tozeroy", fillcolor="rgba(17,24,39,0.15)"))
        for k, v in sis.todos_defuzz(res["agregado"]).items():
            if v is not None:
                destaque = k == defuzz
                rotulo = dict(annotation_text=f"{DEFUZZ[k][1].split(' (')[0]} = {explicacoes.num(v, 1)}",
                              annotation_position="top left") if destaque else {}
                fig.add_vline(x=v, line=dict(color=ui.PALETA[1] if destaque else "#9ca3af", width=3 if destaque else 1,
                                             dash="solid" if destaque else "dash"), **rotulo)
        fig.update_yaxes(range=[-0.03, 1.1])
        st.plotly_chart(fig)
    with col_r:
        st.markdown("##### Resultado")
        st.metric(f"{sis.saida['nome']} ({sis.saida.get('unidade', '')})", explicacoes.num(res["saida"]))
        outros = sis.todos_defuzz(res["agregado"])
        for k, v in outros.items():
            if k != defuzz:
                st.metric(DEFUZZ[k][1], explicacoes.num(v), help="Mesmo conjunto agregado, outro método de defuzzificação.")
        if spec["config"] == {"e": "min", "implicacao": "min", "agregacao": "max", "defuzz": defuzz} and defuzz == "centroide":
            ref = resolver_skfuzzy(spec, valores)
            if ref is not None and res["saida"] is not None:
                st.success(f"Checkpoint: o scikit-fuzzy calcula {explicacoes.num(ref, 3)}. Diferença de "
                           f"{abs(ref - res['saida']):.4f}.", icon=":material/verified:")

    st.markdown("##### Superfície de mapeamento")
    nomes = [e["nome"] for e in sis.entradas]

    @st.cache_data(show_spinner="Calculando superfície...")
    def superficie(spec_json, vx, vy, fixos_json, defuzz):
        s = SistemaFuzzy(json.loads(spec_json), n_pontos=301)
        xs = s.universo(vx, 25)
        ys = s.universo(vy, 25)
        base = json.loads(fixos_json)
        Z = np.full((25, 25), np.nan)
        for i, yv in enumerate(ys):
            for j, xv in enumerate(xs):
                base[vx], base[vy] = xv, yv
                r = s.inferir(base, defuzz=defuzz)["saida"]
                Z[i, j] = np.nan if r is None else r
        return xs, ys, Z

    if len(nomes) >= 2:
        c1, c2 = st.columns(2)
        vx = c1.selectbox("Eixo x", nomes, index=0)
        vy = c2.selectbox("Eixo y", [n for n in nomes if n != vx], index=0)
        xs, ys, Z = superficie(json.dumps(spec), vx, vy, json.dumps(valores), defuzz)
        fig = go.Figure(go.Surface(x=xs, y=ys, z=Z, colorscale="Viridis", colorbar=dict(title=sis.saida["nome"])))
        fig.add_trace(go.Scatter3d(x=[valores[vx]], y=[valores[vy]], z=[res["saida"] if res["saida"] is not None else np.nan],
                                   mode="markers", marker=dict(size=6, color="red"), name="ponto atual"))
        fig.update_layout(height=480, margin=dict(l=0, r=0, t=10, b=0),
                          scene=dict(xaxis_title=vx, yaxis_title=vy, zaxis_title=sis.saida["nome"], **ui.CENA_3D))
        st.plotly_chart(fig)
        if len(nomes) > 2:
            st.caption("As demais entradas ficam fixas nos valores dos sliders.")

    ctx = {"sistema": spec["nome"], "operadores": spec["config"], "entradas": res["entradas"],
           "graus_de_pertinencia": {v: {t: round(g, 3) for t, g in gs.items() if g > 1e-6} for v, gs in res["graus"].items()},
           "regras_disparadas": [{"regra": a["texto"], "forca": round(a["forca"], 3)} for a in res["ativacoes"] if a["forca"] > 1e-6],
           "saida": res["saida"], "defuzzificacao": DEFUZZ[defuzz][1]}
    st.session_state["contexto_tutor"] = ctx
    ui.explicacao(
        "inferencia",
        "Explique, etapa por etapa, como o sistema de Mamdani chegou à saída: fuzzificação, ativação das regras, "
        "implicação, agregação e defuzzificação.",
        ctx,
        lambda: explicacoes.inferencia(res),
    )

with aba2:
    st.markdown("Projeto de um sistema nebuloso de Mamdani para "
                "**aproximar a função y = x²**, com x em [−2, 2]. A entrada usa funções gaussianas e cada regra liga um "
                "termo de x a um termo de y (por exemplo, SE x é A1 ENTÃO y é B3).")
    c1, c2 = st.columns([1, 2.2])
    with c1:
        n = st.select_slider("Funções de pertinência na entrada", [3, 5, 7, 9], value=5)
        dz = st.radio("Defuzzificação", ["centroide", "mom"], format_func=lambda k: DEFUZZ[k][1], key="dz_parabola")

    @st.cache_data
    def curva(n, dz):
        return aproximacao.curva(n, dz)

    xs, ys, met = curva(n, dz)
    sp = aproximacao.spec_parabola(n)
    with c2:
        fig = ui.fig_base("Superfície de mapeamento (curva y em função de x)", 340, "x", "y")
        fig.add_trace(go.Scatter(x=xs, y=xs ** 2, name="y = x²", line=dict(color="#9ca3af", width=2, dash="dash")))
        fig.add_trace(go.Scatter(x=xs, y=ys, name=f"sistema nebuloso ({DEFUZZ[dz][1].split(' (')[0].lower()})",
                                 line=dict(color=ui.PALETA[0], width=3)))
        fig.update_layout(hovermode="x unified")
        st.plotly_chart(fig)
    m = st.columns(4)
    m[0].metric("Erro RMS", explicacoes.num(met["erro_rms"], 3))
    m[1].metric("Erro máximo", explicacoes.num(met["erro_max"], 3))
    m[2].metric("y em x = 0 (exato 0)", explicacoes.num(met["y_em_0"], 3))
    m[3].metric("y em x = 2 (exato 4)", explicacoes.num(met["y_em_2"], 3))
    s = SistemaFuzzy(sp)
    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(ui.fig_variavel(s.entradas[0], altura=240), key="par_x")
    with c2:
        st.plotly_chart(ui.fig_variavel(s.saida, altura=240), key="par_y")
    st.caption("Regras: " + " · ".join(s.texto_regra(i).replace("SE ", "").replace(" ENTÃO ", " → ") for i in range(len(s.regras))))
    ctx = {"n": n, "defuzz": DEFUZZ[dz][1], "defuzz_chave": dz, **met}
    ui.explicacao(
        "parabola",
        "Explique a qualidade da aproximação de y = x² com este número de funções de pertinência e este método de "
        "defuzzificação, comparando com o que se espera do centro de gravidade e da média dos máximos.",
        ctx,
        lambda: explicacoes.parabola(ctx),
    )
