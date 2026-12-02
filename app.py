"""Professor de IA: Sistemas Fuzzy Explicados por Inteligência Artificial Generativa.

Execute com:  streamlit run app.py
"""

import pandas  # noqa: F401  (carregado antes dos gráficos para evitar importação parcial com várias sessões)
import os

import streamlit as st

import ui

st.set_page_config(page_title="Professor de IA: Sistemas Fuzzy", page_icon=":material/blur_on:", layout="wide",
                   initial_sidebar_state=os.environ.get("TUTOR_BARRA_LATERAL", "auto"))

PAGINAS = {
    "Conteúdo": [
        st.Page("paginas/inicio.py", title="Início", icon=":material/home:", default=True),
        st.Page("paginas/introducao.py", title="1. Introdução e aplicações", icon=":material/lightbulb:"),
        st.Page("paginas/conjuntos.py", title="2. Conjuntos nebulosos", icon=":material/blur_on:"),
        st.Page("paginas/relacoes.py", title="3. Relações nebulosas", icon=":material/grid_on:"),
        st.Page("paginas/raciocinio.py", title="4. Raciocínio e inferência", icon=":material/account_tree:"),
        st.Page("paginas/inferencia.py", title="5. Sistemas de inferência", icon=":material/settings_suggest:"),
        st.Page("paginas/controle.py", title="6. Controle nebuloso", icon=":material/water:"),
    ],
    "Interagir com a IA": [
        st.Page("paginas/gerador.py", title="Gerador de exemplos", icon=":material/auto_awesome:"),
        st.Page("paginas/tutor.py", title="Tutor (chatbot)", icon=":material/forum:"),
        st.Page("paginas/quiz.py", title="Quiz", icon=":material/quiz:"),
    ],
    "Rigor técnico": [
        st.Page("paginas/validacao.py", title="Validação e referências", icon=":material/verified:"),
    ],
}

nav = st.navigation(PAGINAS)
ui.barra_lateral()
nav.run()
