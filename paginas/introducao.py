import numpy as np
import plotly.graph_objects as go
import streamlit as st

import ui
from core import explicacoes
from core.motor import SistemaFuzzy

st.title("1. Introdução e aplicações")
st.caption("O que é e para que serve um sistema nebuloso.")

aba1, aba2, aba3 = st.tabs(["O que é?", "Para que serve?", "Aplicações"])

CHUVEIRO = {
    "nome": "Chuveiro",
    "descricao": "Controle da temperatura do chuveiro.",
    "entradas": [{"nome": "temperatura", "unidade": "°C", "universo": [20, 50], "termos": [
        {"nome": "baixa", "tipo": "trapmf", "params": [20, 20, 30, 40]},
        {"nome": "alta", "tipo": "trapmf", "params": [30, 40, 50, 50]}]}],
    "saida": {"nome": "ajuste_vazao", "unidade": "% da vazão de água fria", "universo": [-50, 50], "termos": [
        {"nome": "reduza", "tipo": "trimf", "params": [-50, -50, 0]},
        {"nome": "aumente", "tipo": "trimf", "params": [0, 50, 50]}]},
    "regras": [{"se": {"temperatura": "alta"}, "entao": "aumente"},
               {"se": {"temperatura": "baixa"}, "entao": "reduza"}],
    "config": {"e": "min", "implicacao": "min", "agregacao": "max", "defuzz": "centroide"},
}

with aba1:
    st.markdown(
        "No mundo real existem conceitos como **números próximos de 10**, **pessoas altas**, **pessoas velhas** e "
        "**temperatura média**, difíceis de definir com conjuntos ordinários. Os conjuntos nebulosos foram propostos por "
        "L. A. Zadeh em 1965, no artigo *Fuzzy Sets*."
    )
    st.markdown("##### Conhecimento objetivo e conhecimento subjetivo")
    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("**Conhecimento objetivo** · modelo matemático")
            st.caption("Controle de nível: modelo baseado nas leis da física.")
            st.latex(r"A\,\frac{dH}{dt} + C_d\,a\,\sqrt{2gH} = Q_i")
    with c2:
        with st.container(border=True):
            st.markdown("**Conhecimento subjetivo** · especialista, regras linguísticas")
            st.caption("Operador controlando a vazão de entrada, com e(t) = h(t) − h_ref(t).")
            st.markdown("SE erro é positivo grande ENTÃO ação é \"fechar muito\"  \n"
                        "SE erro é negativo grande ENTÃO ação é \"abrir muito\"  \n"
                        "SE erro é próximo de zero ENTÃO ação é \"manter\"")
    st.page_link("paginas/controle.py", label="Ver o controle de nível funcionando", icon=":material/water:")
    st.markdown(
        "Sistemas nebulosos permitem usar os dois tipos de conhecimento. Eles capturam informações imprecisas "
        "descritas em linguagem natural e as convertem para formato numérico. Formalmente, um sistema nebuloso é um "
        "**mapeamento não linear de um vetor de entrada em um vetor de saída**."
    )
    st.graphviz_chart("""
digraph {
  rankdir=LR; node [shape=box, style="rounded,filled", fillcolor="#eff6ff", color="#2563eb", fontname="Helvetica"];
  x [label="Entrada x\\n(valor numérico)", fillcolor="#f8fafc", color="#94a3b8"];
  r [label="Regras SE-ENTÃO\\n(conhecimento subjetivo)"];
  a [label="Agregação"];
  d [label="Defuzzificação"];
  y [label="Saída y\\n(valor numérico)", fillcolor="#f8fafc", color="#94a3b8"];
  x -> r -> a -> d -> y;
}
""")

    st.markdown("##### Exemplo: controle do chuveiro")
    st.markdown("SE temperatura é **alta** ENTÃO **aumente** a vazão (de água fria)  \n"
                "SE temperatura é **baixa** ENTÃO **reduza** a vazão")
    sis = SistemaFuzzy(CHUVEIRO)
    c1, c2 = st.columns([1, 1.4])
    with c1:
        temp = st.slider("Temperatura da água (°C)", 20.0, 50.0, 37.0, 0.5)
        res = sis.inferir({"temperatura": temp})
        st.plotly_chart(ui.fig_variavel(sis.entradas[0], temp, res["graus"]["temperatura"], altura=240))
        st.metric("Ajuste da vazão de água fria", f"{explicacoes.num(res['saida'], 1)} %")
    with c2:
        xs = np.linspace(20, 50, 121)
        ys = [sis.inferir({"temperatura": v})["saida"] for v in xs]
        fig = ui.fig_base("Mapeamento não linear: temperatura → ajuste da vazão", 330, "temperatura (°C)", "ajuste (%)")
        fig.add_trace(go.Scatter(x=xs, y=ys, line=dict(color=ui.PALETA[0], width=3), name="saída do sistema"))
        fig.add_trace(go.Scatter(x=[temp], y=[res["saida"]], mode="markers", marker=dict(size=12, color=ui.PALETA[1]),
                                 name="ponto atual"))
        fig.update_layout(hovermode="closest")
        st.plotly_chart(fig)
    st.session_state["contexto_tutor"] = {"exemplo": "chuveiro", "temperatura": temp, "graus": res["graus"],
                                          "saida": res["saida"]}
    ui.explicacao(
        "chuveiro",
        "Explique como as duas regras do chuveiro geram a saída para esta temperatura e por que a curva de saída "
        "mostra um mapeamento não linear entre a temperatura e o ajuste da vazão.",
        {"regras": ["SE temperatura é alta ENTÃO aumente a vazão", "SE temperatura é baixa ENTÃO reduza a vazão"],
         "temperatura": temp, "graus": res["graus"],
         "forcas": [a["forca"] for a in res["ativacoes"]], "ajuste_vazao_%": res["saida"]},
        lambda: explicacoes.inferencia(res),
    )

    st.markdown("##### Abordagens para desenvolver sistemas nebulosos")
    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("**Baseada em modelos**")
            st.markdown("- Informação objetiva = modelo matemático\n- Informação subjetiva = afirmações linguísticas")
    with c2:
        with st.container(border=True):
            st.markdown("**Model free** · abordagem usada neste programa")
            st.markdown("- Informação linguística coletada de conhecimento prévio\n"
                        "- Ajuste fino de parâmetros a partir de dados (alternativa: utilizar apenas dados)")

with aba2:
    st.markdown("Áreas potenciais de aplicação:")
    tarefas = [
        ("Agrupamento", "Explorar semelhanças entre padrões e agrupar padrões parecidos, sem classes conhecidas de antemão.", "Garimpagem de dados (data mining)."),
        ("Classificação de padrões", "Atribuir um padrão de entrada a uma das várias classes pré-definidas.", "Reconhecimento de caracteres e de voz, análise de crédito, diagnóstico de falhas."),
        ("Aproximação de funções", "Encontrar uma estimativa f' de uma função desconhecida f a partir de pares entrada-saída.", "Problemas de modelagem. Veja a aproximação de y = x² na página Sistemas de inferência."),
        ("Previsão", "Dado um conjunto de exemplos y(t₁), ..., y(tₙ), prever a saída no instante tₙ₊₁.", "Previsão do tempo, de falências, de ações na bolsa, de carga e de vazões."),
        ("Controle", "Definir a ação sobre um processo a partir de regras de um operador.", "Controle de nível e de temperatura. Veja a página Controle nebuloso."),
    ]
    cols = st.columns(len(tarefas))
    for col, (titulo, desc, ex) in zip(cols, tarefas):
        with col:
            with st.container(border=True, height=300):
                st.markdown(f"**{titulo}**")
                st.caption(desc)
                st.markdown(f"*Exemplos:* {ex}")

with aba3:
    st.markdown("Aplicações consolidadas de sistemas nebulosos. O botão leva a área ao Gerador de "
                "exemplos, onde a IA monta um sistema nebuloso para ela.")
    areas = [
        ("Controle de processos", "Temperatura, pressão, vazão e nível em plantas químicas, refinarias e fábricas.", "controle de temperatura de um forno industrial"),
        ("Eletrodomésticos", "Máquinas de lavar, aspiradores de pó, ar-condicionado e micro-ondas.", "máquina de lavar roupas"),
        ("Automóveis", "Controle de tração e estabilidade e transmissão automática.", "troca de marchas de uma transmissão automática"),
        ("Robótica", "Navegação de robôs e controle de movimento.", "velocidade de um robô que desvia de obstáculos"),
        ("Sistemas especialistas", "Apoio ao diagnóstico e monitoramento de sinais.", "alerta de manutenção de um motor pela vibração e temperatura"),
        ("Previsão e análise de dados", "Séries temporais e mineração de dados.", "previsão de demanda de energia de um prédio"),
        ("Imagens e sinais", "Reconhecimento de padrões e filtragem de ruído.", "ajuste de brilho de uma imagem pela iluminação"),
        ("Gestão de recursos", "Energia em redes e edifícios e irrigação.", "irrigação automática de uma horta"),
        ("Finanças", "Avaliação de crédito e decisões de investimento.", "avaliação de risco de crédito"),
        ("Planejamento e otimização", "Logística, estoques e semáforos.", "tempo de verde de um semáforo pelo tamanho da fila"),
        ("Entretenimento e jogos", "Personagens e recomendação de conteúdo.", "comportamento de um personagem de jogo"),
        ("Agricultura", "Controle de estufas e monitoramento de culturas.", "controle de temperatura e umidade de uma estufa"),
        ("Meio ambiente", "Monitoramento ambiental e gestão de resíduos.", "índice de qualidade do ar"),
        ("Educação", "Sistemas tutores inteligentes e avaliação de desempenho.", "nível de dificuldade de exercícios para um estudante"),
        ("Segurança", "Vigilância e autenticação biométrica.", "nível de alerta de um sistema de vigilância"),
    ]
    for i in range(0, len(areas), 3):
        cols = st.columns(3)
        for col, (titulo, desc, pedido) in zip(cols, areas[i:i + 3]):
            with col:
                with st.container(border=True, height=190):
                    st.markdown(f"**{titulo}**")
                    st.caption(desc)
                    if st.button("Gerar exemplo com IA", key=f"area_{titulo}", icon=":material/auto_awesome:"):
                        st.session_state["ger_pedido"] = pedido
                        st.session_state["ger_origem"] = titulo
                        st.switch_page("paginas/gerador.py")
