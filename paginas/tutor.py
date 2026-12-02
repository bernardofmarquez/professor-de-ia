import json

import streamlit as st

import ui
from core import conhecimento as kb
from core import ia

st.title("Tutor virtual")
st.caption("Pergunte sobre sistemas nebulosos. As respostas se adaptam ao nível escolhido na barra lateral.")

SUGESTOES = [
    "O que é um sistema nebuloso?",
    "Grau de pertinência é a mesma coisa que probabilidade?",
    "O que é uma t-norma?",
    "Como funciona a composição de relações nebulosas?",
    "O que é o modus ponens generalizado?",
    "Como funciona o modelo de Sugeno?",
]

if "chat" not in st.session_state:
    st.session_state["chat"] = []

c1, c2 = st.columns([3, 1])
usar_ctx = c1.toggle("Considerar a última simulação feita no app", value=True,
                     help="Envia ao tutor os números da última inferência ou decisão do controlador que você explorou.")
if c2.button("Limpar conversa", icon=":material/delete:"):
    st.session_state["chat"] = []
    st.session_state.pop("tutor_sug", None)
    st.rerun()

if not ui.ia_ativa():
    st.info("Modo offline: o tutor responde com a base de perguntas revisadas. Configure a IA na barra lateral para respostas livres.",
            icon=":material/info:")


def responder(pergunta: str) -> dict:
    achados = kb.buscar_faq(pergunta, n=2)
    refs = sorted({r for _, item in achados for r in item["refs"]})
    if ui.ia_ativa():
        material = "\n\n".join(f"P: {item['pergunta']}\nR: {item['resposta']}" for _, item in achados) or "(nenhum)"
        ctx = st.session_state.get("contexto_tutor") if usar_ctx else None
        conteudo = (
            "MATERIAL DE REFERÊNCIA REVISADO (use como base se for relevante, sem copiar o texto e sem contradizê-lo):\n"
            f"{material}\n\n"
            + (f"CONTEXTO DA ÚLTIMA SIMULAÇÃO DO ESTUDANTE (use só se a pergunta for sobre ela):\n"
               f"{json.dumps(ia.arredondar(ctx), ensure_ascii=False, default=float)}\n\n" if ctx else "")
            + f"PERGUNTA DO ESTUDANTE: {pergunta}"
        )
        historico = [{"role": m["role"], "content": m["content"]} for m in st.session_state["chat"][-8:]]
        try:
            texto = ia.gerar(ui.cfg_ia(), historico + [{"role": "user", "content": conteudo}], origem="tutor")
            return {"content": texto, "fonte": f"IA ({ia.ultimo_modelo or ui.cfg_ia()['modelo']})", "refs": refs}
        except ia.IAErro as exc:
            fonte_erro = f". {exc}"
    else:
        fonte_erro = ""
    if achados:
        _, item = achados[0]
        texto = f"**{item['pergunta']}**\n\n{item['resposta']}"
        if len(achados) > 1:
            texto += f"\n\n*Tema relacionado:* {achados[1][1]['pergunta']}"
        return {"content": texto, "fonte": "Base revisada (modo offline)" + fonte_erro, "refs": item["refs"]}
    temas = "\n".join(f"- {item['pergunta']}" for item in kb.FAQ[:8])
    return {"content": "Não encontrei esse tema na base revisada. Experimente perguntar sobre:\n\n" + temas,
            "fonte": "Base revisada (modo offline)" + fonte_erro, "refs": []}


def mostrar(m):
    with st.chat_message(m["role"], avatar=":material/school:" if m["role"] == "assistant" else ":material/person:"):
        st.markdown(ia.virgula_decimal(m["content"]))
        if m["role"] == "assistant":
            rodape = m.get("fonte", "")
            if m.get("refs"):
                rodape += " · Referências: " + ", ".join(kb.CITACAO_CURTA.get(r, r) for r in m["refs"])
            st.caption(rodape)


for m in st.session_state["chat"]:
    mostrar(m)

pendente = st.session_state.pop("pergunta_pendente", None)
if not st.session_state["chat"] and not pendente:
    escolha = st.pills("Comece por aqui", SUGESTOES, key="tutor_sug")
    if escolha:
        pendente = escolha

pergunta = st.chat_input("Digite sua dúvida sobre sistemas nebulosos") or pendente
if pergunta:
    m_user = {"role": "user", "content": pergunta}
    mostrar(m_user)
    with st.spinner("Pensando..."):
        resp = responder(pergunta)
    st.session_state["chat"].append(m_user)
    m_resp = {"role": "assistant", **resp}
    st.session_state["chat"].append(m_resp)
    mostrar(m_resp)
