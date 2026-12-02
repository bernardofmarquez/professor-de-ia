"""Componentes de interface compartilhados entre as páginas."""
from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from core import ia
from core import mf as mfmod

PALETA = ["#2563eb", "#dc2626", "#16a34a", "#d97706", "#7c3aed", "#0891b2", "#db2777"]
COR_DESTAQUE = "#111827"


def cfg_ia() -> dict:
    return {
        "provedor": st.session_state.get("provedor", "offline"),
        "chave": st.session_state.get("chave", ""),
        "modelo": st.session_state.get("modelo", ""),
        "nivel": st.session_state.get("nivel", "Intermediário"),
    }


def ia_ativa() -> bool:
    if ia.modo_replay():
        return True
    c = cfg_ia()
    return c["provedor"] != "offline" and bool(c["chave"] or ia.chave_ambiente(c["provedor"]))


CAMPOS_IA = {"provedor": "offline", "chave": "", "modelo": "", "nivel": "Intermediário"}


def _guardar(campo: str):
    st.session_state[campo] = st.session_state[f"_w_{campo}"]


def _widget(campo: str) -> dict:
    """Argumentos de um widget da barra lateral que guarda o valor numa chave comum do session_state.

    O st.switch_page descarta o estado dos widgets. Sem isso, ao abrir uma página por um botão (como
    "Gerar exemplo com IA"), o provedor voltava para offline e a chave de API sumia. A chave comum
    sobrevive à troca de página e devolve o valor ao widget antes de ele ser criado.
    """
    st.session_state.setdefault(campo, CAMPOS_IA[campo])
    st.session_state[f"_w_{campo}"] = st.session_state[campo]
    return {"key": f"_w_{campo}", "on_change": _guardar, "args": (campo,)}


def barra_lateral():
    with st.sidebar:
        st.markdown("### Inteligência artificial")
        if ia.modo_replay():
            st.session_state["provedor"] = "gemini"
            st.session_state["modelo"] = ia.modelo_replay() or ia.MODELOS_PADRAO["gemini"]
            st.success(f"Google Gemini ({st.session_state['modelo']})", icon=":material/check_circle:")
            st.selectbox("Nível do estudante", list(ia.NIVEIS), **_widget("nivel"),
                         help="A IA adapta a linguagem das explicações e do tutor a este nível.")
            st.divider()
            st.caption("Trabalho final de Sistemas Nebulosos, UFMG. Explicações por IA generativa ancoradas em valores calculados pelo programa.")
            return
        if "provedor" not in st.session_state and ia.chave_ambiente("gemini"):
            st.session_state["provedor"] = "gemini"  # versão online com chave própria: a IA já começa ligada
        prov = st.selectbox(
            "Provedor",
            list(ia.PROVEDORES),
            format_func=lambda k: ia.PROVEDORES[k],
            **_widget("provedor"),
        )
        if prov != "offline":
            if st.session_state.get("_prov_ant") != prov:
                st.session_state["modelo"] = ia.MODELOS_PADRAO[prov]
                st.session_state["_prov_ant"] = prov
            amb = ia.chave_ambiente(prov)
            st.text_input(
                "Chave de API",
                type="password",
                placeholder="lida da variável de ambiente" if amb else "cole aqui a sua chave",
                help=f"Também pode ser definida na variável de ambiente {ia.VARIAVEIS_AMBIENTE[prov]}.",
                **_widget("chave"),
            )
            st.text_input("Modelo", **_widget("modelo"))
            if ia_ativa():
                st.success("IA configurada", icon=":material/check_circle:")
            else:
                st.warning("Sem chave. As explicações usarão o modo offline.", icon=":material/key_off:")
        st.selectbox("Nível do estudante", list(ia.NIVEIS), **_widget("nivel"),
                     help="A IA adapta a linguagem das explicações e do tutor a este nível.")
        st.divider()
        st.caption("Trabalho final de Sistemas Nebulosos, UFMG. Explicações por IA generativa ancoradas em valores calculados pelo programa.")


def explicacao(chave: str, tarefa: str, contexto: dict, fallback, rotulo: str = "Explicar com IA"):
    """Botão que gera explicação pelo LLM ou, sem IA, pelo texto determinístico."""
    estado = f"_exp_{chave}"
    clicou = st.button(rotulo, key=f"btn_{chave}", icon=":material/auto_awesome:", type="primary")
    if clicou:
        if ia_ativa():
            with st.spinner("Gerando explicação... (se o servidor estiver ocupado, o programa tenta de novo sozinho)"):
                try:
                    texto = ia.explicar(cfg_ia(), tarefa, contexto, origem=chave)
                    st.session_state[estado] = (texto, f"Gerado por IA ({ia.ultimo_modelo or cfg_ia()['modelo']})")
                except ia.IAErro as exc:
                    st.session_state[estado] = (fallback(), f"Modo offline. {exc}")
        else:
            st.session_state[estado] = (fallback(), "Modo offline (explicação por regras, sem IA)")
    if estado in st.session_state:
        texto, fonte = st.session_state[estado]
        with st.container(border=True):
            st.caption(fonte)
            st.markdown(ia.virgula_decimal(texto))


def fig_base(titulo: str = "", altura: int = 320, x_titulo: str = "", y_titulo: str = "μ(x)") -> go.Figure:
    fig = go.Figure()
    fig.update_layout(
        title=dict(text=titulo, font=dict(size=15)),
        height=altura,
        margin=dict(l=10, r=10, t=40 if titulo else 10, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        xaxis_title=x_titulo,
        yaxis_title=y_titulo,
        template="plotly_white",
        hovermode="x unified",
    )
    return fig


def fig_variavel(var: dict, valor: float | None = None, graus: dict | None = None, altura: int = 260) -> go.Figure:
    lo, hi = map(float, var["universo"])
    x = np.linspace(lo, hi, 401)
    unidade = f" ({var['unidade']})" if var.get("unidade") else ""
    fig = fig_base(var["nome"], altura, x_titulo=var["nome"] + unidade)
    for i, t in enumerate(var["termos"]):
        mu = mfmod.avaliar(t["tipo"], t["params"], x)
        fig.add_trace(go.Scatter(x=x, y=mu, name=t["nome"], line=dict(color=PALETA[i % len(PALETA)], width=2.5)))
    if valor is not None:
        fig.add_vline(x=valor, line=dict(color=COR_DESTAQUE, dash="dash"))
        if graus:
            for i, t in enumerate(var["termos"]):
                g = graus.get(t["nome"], 0.0)
                if g > 1e-6:
                    fig.add_trace(go.Scatter(
                        x=[valor], y=[g], mode="markers+text", text=[f"{g:.2f}"], textposition="middle right",
                        marker=dict(size=10, color=PALETA[i % len(PALETA)]), showlegend=False, hoverinfo="skip"))
    fig.update_yaxes(range=[-0.03, 1.1])
    return fig


CENA_3D = dict(aspectmode="cube", camera=dict(eye=dict(x=1.7, y=-1.7, z=1.1)))


def tabela_regras(sis, forcas: list | None = None):
    """``sis`` é um SistemaFuzzy (regras já normalizadas)."""
    linhas = []
    for i, r in enumerate(sis.regras):
        linha = {"#": i + 1}
        for e in sis.entradas:
            linha[e["nome"]] = r["se"].get(e["nome"], "qualquer")
        linha[f"→ {sis.saida['nome']}"] = r["entao"]
        if forcas is not None:
            linha["força"] = forcas[i]
        linhas.append(linha)
    return linhas
