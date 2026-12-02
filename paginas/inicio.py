import numpy as np
import plotly.graph_objects as go
import streamlit as st

import ui
from core import explicacoes
from core import mf as mfmod

st.title("Professor de IA")
st.markdown("#### Sistemas Fuzzy Explicados por Inteligência Artificial Generativa")
st.markdown(
    "Tutor virtual de sistemas nebulosos. Cada página combina uma simulação "
    "interativa, calculada por um motor de inferência verificado, com explicações geradas por um modelo de linguagem "
    "a partir dos números da própria simulação. A IA explica, mas não calcula."
)

col_txt, col_fig = st.columns([1.05, 1])
with col_fig:
    altura = st.slider("Experimente: altura de uma pessoa (m)", 1.50, 2.10, 1.78, 0.01)
    x = np.linspace(1.5, 2.1, 601)
    crisp = (x >= 1.80).astype(float)
    nebuloso = mfmod.avaliar("trapmf", [1.60, 1.85, 2.1, 2.1], x)
    fig = ui.fig_base("\"Pessoas altas\"", 260, "altura (m)")
    fig.add_trace(go.Scatter(x=x, y=crisp, name="conjunto ordinário", line=dict(color=ui.PALETA[1], width=2.5, shape="hv")))
    fig.add_trace(go.Scatter(x=x, y=nebuloso, name="conjunto nebuloso", line=dict(color=ui.PALETA[0], width=3)))
    fig.add_vline(x=altura, line=dict(color=ui.COR_DESTAQUE, dash="dash"))
    st.plotly_chart(fig)
    c1, c2 = st.columns(2)
    c1.metric("Função característica", f"{1 if altura >= 1.80 else 0}")
    c2.metric("Função de pertinência", explicacoes.num(mfmod.grau("trapmf", [1.60, 1.85, 2.1, 2.1], altura)))

with col_txt:
    st.markdown("##### Conteúdo")
    st.page_link("paginas/introducao.py", label="**1. Introdução e aplicações.** O que é e para que serve um sistema nebuloso", icon=":material/lightbulb:")
    st.page_link("paginas/conjuntos.py", label="**2. Conjuntos nebulosos.** Notação, funções de pertinência, propriedades e operadores", icon=":material/blur_on:")
    st.page_link("paginas/relacoes.py", label="**3. Relações nebulosas.** Relação nebulosa e composição max-min e max-produto", icon=":material/grid_on:")
    st.page_link("paginas/raciocinio.py", label="**4. Raciocínio e inferência.** Variável linguística, modus ponens, Mamdani, Sugeno e Tsukamoto", icon=":material/account_tree:")
    st.page_link("paginas/inferencia.py", label="**5. Sistemas de inferência.** Aplicações passo a passo e a aproximação de y = x²", icon=":material/settings_suggest:")
    st.page_link("paginas/controle.py", label="**6. Controle nebuloso.** Controle do nível de um tanque", icon=":material/water:")
    st.markdown("##### Recursos com IA generativa")
    st.page_link("paginas/gerador.py", label="**Gerador de exemplos.** A IA cria um sistema nebuloso para uma aplicação", icon=":material/auto_awesome:")
    st.page_link("paginas/tutor.py", label="**Tutor.** Chatbot que responde dúvidas no seu nível", icon=":material/forum:")
    st.page_link("paginas/quiz.py", label="**Quiz.** Questões do conteúdo e questões inéditas geradas por IA", icon=":material/quiz:")
    st.page_link("paginas/validacao.py", label="**Validação.** Conferência dos cálculos, dos axiomas e registro da IA", icon=":material/verified:")

st.divider()
st.markdown("##### Como a IA generativa foi usada")
c1, c2, c3, c4 = st.columns(4)
with c1:
    with st.container(border=True):
        st.markdown("**Explicações ancoradas**")
        st.caption("O modelo de linguagem recebe os valores calculados (graus, forças das regras, saída) e explica o que aconteceu, sem inventar números.")
with c2:
    with st.container(border=True):
        st.markdown("**Geração de sistemas**")
        st.caption("A IA propõe variáveis, funções de pertinência e regras. Um validador confere e devolve os erros para correção.")
with c3:
    with st.container(border=True):
        st.markdown("**Tutor adaptativo**")
        st.caption("O chatbot ajusta a linguagem ao nível escolhido e consulta uma base de respostas revisadas, com referências bibliográficas.")
with c4:
    with st.container(border=True):
        st.markdown("**Ciclo de revisão**")
        st.caption("Erros no quiz viram recomendações de revisão e podem ser enviados ao tutor com um clique.")

if not ui.ia_ativa():
    st.info(
        "Nenhuma chave de API configurada. Tudo funciona no modo offline, com explicações por regras. "
        "Para ativar a IA, escolha um provedor na barra lateral e cole a chave (o Google AI Studio oferece chave gratuita do Gemini).",
        icon=":material/info:",
    )
