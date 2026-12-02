import json

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import ui
from core import controle as ctl
from core import explicacoes
from core.motor import SistemaFuzzy

st.title("6. Controle nebuloso")
st.caption("Controle do nível de um tanque com as regras de um operador.")

c1, c2 = st.columns([1.1, 1])
with c1:
    st.markdown("O nível h(t) de um tanque é controlado pela **válvula de entrada**. A válvula de saída R fica aberta "
                "e a vazão de saída depende do nível. O erro é definido por")
    st.latex(r"e(t)=h(t)-h_{ref}(t)")
    st.markdown("**Conhecimento objetivo** (modelo baseado nas leis da física), usado aqui para simular o tanque:")
    st.latex(r"A\,\frac{dH}{dt}+C_d\,a\,\sqrt{2gH}=Q_i")
    st.caption(f"A = {explicacoes.num(ctl.TANQUE['A'])} m², C_d a = {explicacoes.num(ctl.TANQUE['Cda'], 4)} m², vazão "
               f"máxima de entrada {explicacoes.num(ctl.TANQUE['Qmax'])} m³/s. O operador age a cada "
               f"{explicacoes.num(ctl.TS, 1)} s.")
with c2:
    st.markdown("**Conhecimento subjetivo** (regras do operador), usado pelo controlador nebuloso:")
    st.markdown("SE erro é **positivo grande** ENTÃO ação é **fechar muito**  \n"
                "SE erro é **negativo grande** ENTÃO ação é **abrir muito**  \n"
                "SE erro é **próximo de zero** ENTÃO ação é **manter**")
    com_variacao = st.toggle("Considerar também a variação do erro", value=True,
                             help="O controlador passa a usar o erro e a variação do erro.")

cen = dict(ctl.CENARIO)
with st.expander("Cenário da simulação", expanded=False):
    a1, a2, a3 = st.columns(3)
    cen["ref1"] = a1.slider("Primeira referência (m)", 0.5, 2.0, cen["ref1"], 0.05)
    cen["ref2"] = a2.slider("Segunda referência (m)", 0.5, 2.0, cen["ref2"], 0.05)
    cen["pert"] = a3.slider("Perturbação: aumento da abertura da válvula de saída", 0.0, 0.8, cen["pert"], 0.05)

tabela = None
if com_variacao:
    with st.expander("Base de regras do operador (editável)", expanded=False):
        st.markdown("Linhas: erro. Colunas: variação do erro. Células: ação sobre a válvula de entrada.")
        df = pd.DataFrame(ctl.tabela_padrao(), index=[f"erro {ctl.NOME_ERRO[e]}" for e in ctl.ERRO],
                          columns=[f"variação {ctl.NOME_VAR[v].split(' (')[0]}" for v in ctl.VAR])
        edit = st.data_editor(df, key="tab_operador",
                              column_config={c: st.column_config.SelectboxColumn(c, options=ctl.ACOES, required=True)
                                             for c in df.columns})
        tabela = edit.values.tolist()
spec = ctl.spec_controlador(com_variacao, tabela)


@st.cache_data(show_spinner="Simulando o tanque...")
def rodar(spec_json, cen_json):
    return ctl.simular(json.loads(spec_json), json.loads(cen_json))


r = rodar(json.dumps(spec), json.dumps(cen))
t = r["t"]
fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.65, 0.35], vertical_spacing=0.06)
fig.add_trace(go.Scatter(x=t, y=r["ref"], name="h_ref", line=dict(color="#6b7280", dash="dash")), 1, 1)
fig.add_trace(go.Scatter(x=t, y=r["h"], name="nível h(t)", line=dict(color=ui.PALETA[0], width=3)), 1, 1)
fig.add_trace(go.Scatter(x=t, y=r["u"], name="abertura da válvula de entrada", line=dict(color=ui.PALETA[2], width=2)), 2, 1)
fig.add_vline(x=cen["t_pert"], line=dict(color=ui.PALETA[3], dash="dot"), annotation_text="perturbação")
fig.update_yaxes(title_text="nível (m)", row=1, col=1)
fig.update_yaxes(title_text="abertura", range=[-0.05, 1.05], row=2, col=1)
fig.update_xaxes(title_text="tempo (s)", row=2, col=1)
fig.update_layout(height=500, template="plotly_white", margin=dict(l=10, r=10, t=30, b=10), hovermode="x unified",
                  legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
st.plotly_chart(fig)

mt = r["metricas"]
c1, c2 = st.columns([1.1, 1])
with c1:
    st.markdown("##### Desempenho")
    linhas = []
    for nome in ("degrau 1", "degrau 2"):
        d = mt[nome]
        linhas.append({"trecho": nome, "sobressinal (%)": explicacoes.num(d["sobressinal_%"], 1),
                       "acomodação 2 % (s)": "não acomodou" if d["acomodacao_s"] is None else explicacoes.num(d["acomodacao_s"], 1),
                       "erro final (m)": explicacoes.num(round(d["erro_final_m"], 3) + 0.0, 3)})
    st.dataframe(pd.DataFrame(linhas), hide_index=True)
    st.metric("Maior desvio após a perturbação", f"{explicacoes.num(mt['perturbação']['desvio_max_m'] * 100, 1)} cm")
    if not com_variacao:
        st.warning("Só com o erro, o operador continua abrindo ou fechando até o erro mudar de sinal, e o nível oscila. "
                   "Com a variação do erro ele antecipa a correção.", icon=":material/info:")
with c2:
    sis = SistemaFuzzy(spec, n_pontos=201)
    if com_variacao:
        st.markdown("##### Superfície de controle")

        @st.cache_data
        def sup(spec_json):
            s = SistemaFuzzy(json.loads(spec_json), n_pontos=201)
            return s.superficie("erro", "variação do erro", n=21)

        xs, ys, Z = sup(json.dumps(spec))
        fs = go.Figure(go.Surface(x=xs, y=ys, z=Z, colorscale="RdBu", showscale=False))
        fs.update_layout(height=330, margin=dict(l=0, r=0, t=0, b=0),
                         scene=dict(xaxis_title="erro (m)", yaxis_title="variação (m/s)", zaxis_title="ação", **ui.CENA_3D))
        st.plotly_chart(fs)
    else:
        st.markdown("##### Ação em função do erro")
        xs, ys = sis.curva("erro", n=81)
        fc = ui.fig_base("", 300, "erro (m)", "ação (variação da abertura)")
        fc.add_trace(go.Scatter(x=xs, y=ys, line=dict(color=ui.PALETA[0], width=3)))
        st.plotly_chart(fc)



def legivel(texto: str) -> str:
    """Troca as siglas dos termos pelos nomes usados nas regras do operador."""
    for k, v in ctl.NOME_ERRO.items():
        texto = texto.replace(f"erro é {k} ", f"erro é {v} ")
    for k, v in ctl.NOME_VAR.items():
        texto = texto.replace(f"variação do erro é {k} ", f"variação do erro é {v.split(' (')[0]} ")
    return texto


st.divider()
st.markdown("##### Por dentro do controlador: o que o operador nebuloso decidiu em cada instante")
regs = r["registros"]
tempos = [g["t"] for g in regs]
idx = st.select_slider("Instante", options=list(range(len(regs))),
                       value=min(len(regs) - 1, int(np.searchsorted(tempos, cen["t_ref2"] + 4.0))),
                       format_func=lambda i: f"{tempos[i]:.1f} s")
reg = regs[idx]
c1, c2 = st.columns([1.2, 1])
with c1:
    st.plotly_chart(ui.fig_variavel(sis.entradas[0], float(np.clip(reg["erro"], -0.5, 0.5)), reg["graus"]["erro"], altura=250),
                    key="fz_erro")
    if com_variacao:
        st.plotly_chart(ui.fig_variavel(sis.entradas[1], float(np.clip(reg["variacao_erro"], -0.02, 0.02)),
                                        reg["graus"]["variação do erro"], altura=230), key="fz_var")
with c2:
    m = st.columns(2)
    m[0].metric("erro (m)", explicacoes.num(reg["erro"], 3))
    m[1].metric("variação do erro (m/s)", explicacoes.num(reg["variacao_erro"], 4))
    st.metric("Ação (variação da abertura)", explicacoes.num(reg["acao"], 4),
              help="Positiva abre a válvula de entrada, negativa fecha.")
    st.markdown("**Regras ativas**")
    for texto, forca in sorted(reg["regras"], key=lambda x: -x[1])[:4]:
        st.progress(min(1.0, forca), text=f"{legivel(texto)} · força {explicacoes.num(forca)}")
    ctx = {"instante_s": reg["t"], "nivel_m": reg["h"], "referencia_m": reg["ref"], "erro_m": reg["erro"],
           "variacao_erro_m_s": reg["variacao_erro"],
           "regras_ativas": [{"regra": legivel(a), "forca": round(b, 3)} for a, b in sorted(reg["regras"], key=lambda x: -x[1])[:4]],
           "acao": reg["acao"], "abertura_antes": reg["u_ant"], "abertura_depois": reg["u"],
           "definicao_erro": "e = h − h_ref (positivo quando o nível está acima da referência)"}
    st.session_state["contexto_tutor"] = ctx
    ui.explicacao(
        "instante_controle",
        "Explique em linguagem de engenharia por que o operador nebuloso tomou esta decisão neste instante, a partir "
        "do erro, da variação do erro e das regras ativas. A ação é a variação da abertura da válvula de entrada, "
        "obtida pela agregação das regras e pela defuzzificação por centro de gravidade.",
        ctx,
        lambda: explicacoes.controle(reg),
        rotulo="Explicar decisão",
    )
