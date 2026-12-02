import random
from datetime import datetime

import streamlit as st

import ui
from core import conhecimento as kb
from core import ia

st.title("Quiz")
st.caption("Questões revisadas e questões inéditas geradas por IA. Errou? O tutor explica.")

PAGINA_DO_CONCEITO = {
    "Introdução": ("paginas/introducao.py", "Introdução e aplicações"),
    "Conjuntos nebulosos": ("paginas/conjuntos.py", "Conjuntos nebulosos"),
    "Operadores": ("paginas/conjuntos.py", "Conjuntos nebulosos"),
    "Relações": ("paginas/relacoes.py", "Relações nebulosas"),
    "Inferência": ("paginas/raciocinio.py", "Raciocínio e inferência"),
}


def iniciar():
    ordem = list(range(len(kb.QUIZ)))
    random.shuffle(ordem)
    st.session_state.update({
        "quiz_banco": [dict(kb.QUIZ[i], origem="revisada") for i in ordem],
        "quiz_idx": 0, "quiz_resp": None, "quiz_acertos": 0, "quiz_feitas": 0, "quiz_erros": {},
    })


if "quiz_banco" not in st.session_state:
    iniciar()

banco = st.session_state["quiz_banco"]
idx = st.session_state["quiz_idx"]

col_q, col_p = st.columns([2.2, 1])
with col_p:
    with st.container(border=True):
        feitas, acertos = st.session_state["quiz_feitas"], st.session_state["quiz_acertos"]
        st.metric("Acertos", f"{acertos} de {feitas}")
        st.progress(min(idx, len(banco)) / len(banco), text=f"Questão {min(idx + 1, len(banco))} de {len(banco)}")
        erros = st.session_state["quiz_erros"]
        if erros:
            st.markdown("**Revise primeiro**")
            for conc, n in sorted(erros.items(), key=lambda x: -x[1]):
                pag, rot = PAGINA_DO_CONCEITO.get(conc, ("paginas/tutor.py", "Tutor"))
                st.page_link(pag, label=f"{conc} ({n} erro{'s' if n > 1 else ''}) → {rot}", icon=":material/replay:")
        if st.button("Recomeçar", icon=":material/restart_alt:"):
            iniciar()
            st.rerun()

    with st.container(border=True):
        st.markdown("**Questão inédita gerada por IA**")
        conceito = st.selectbox("Conceito", list(PAGINA_DO_CONCEITO), key="quiz_conc")
        if st.button("Gerar questão", icon=":material/auto_awesome:", disabled=not ui.ia_ativa(),
                     help=None if ui.ia_ativa() else "Configure a IA na barra lateral."):
            with st.spinner("Gerando e validando..."):
                try:
                    bruto = ia.gerar(ui.cfg_ia(), [{"role": "user", "content": f"Conceito: {conceito}. Nível: {ui.cfg_ia()['nivel']}."}],
                                     sistema=ia.PROMPT_QUIZ, json_saida=True, origem="quiz")
                    q = ia.extrair_json(bruto)
                    alts = q.get("alternativas", [])
                    ok = (isinstance(q.get("pergunta"), str) and isinstance(alts, list) and len(alts) == 4
                          and len({str(a).strip() for a in alts}) == 4 and isinstance(q.get("correta"), int) and 0 <= q["correta"] <= 3)
                    if not ok:
                        st.error("A questão gerada não passou na validação de formato. Tente novamente.")
                    else:
                        q.update(conceito=conceito, origem="ia", refs=[])
                        banco.insert(idx if st.session_state["quiz_resp"] is None else idx + 1, q)
                        if st.session_state["quiz_resp"] is not None:
                            st.session_state["quiz_idx"] += 1
                            st.session_state["quiz_resp"] = None
                        st.rerun()
                except (ia.IAErro, ValueError) as exc:
                    st.error(str(exc))

with col_q:
    if idx >= len(banco):
        st.success(f"Fim do quiz. Você acertou {st.session_state['quiz_acertos']} de {st.session_state['quiz_feitas']}.",
                   icon=":material/celebration:")
        st.stop()
    q = banco[idx]
    with st.container(border=True):
        st.caption(f"{q['conceito']} · " + ("questão revisada" if q["origem"] == "revisada" else "gerada por IA, não revisada"))
        st.markdown(f"#### {q['pergunta']}")
        resp = st.session_state["quiz_resp"]
        escolha = st.radio("Alternativas", list(range(4)), format_func=lambda i: q["alternativas"][i], index=resp,
                           key=f"quiz_radio_{idx}_{q['pergunta'][:20]}", disabled=resp is not None, label_visibility="collapsed")
        if resp is None:
            if st.button("Responder", type="primary", disabled=escolha is None):
                st.session_state["quiz_resp"] = escolha
                st.session_state["quiz_feitas"] += 1
                if escolha == q["correta"]:
                    st.session_state["quiz_acertos"] += 1
                else:
                    st.session_state["quiz_erros"][q["conceito"]] = st.session_state["quiz_erros"].get(q["conceito"], 0) + 1
                st.rerun()
        else:
            certo = resp == q["correta"]
            if certo:
                st.success(f"**Correto.** {q['explicacao']}", icon=":material/check_circle:")
            else:
                certa_txt = q["alternativas"][q["correta"]].rstrip(".")
                st.error(f"**Resposta certa: {certa_txt}.** {q['explicacao']}", icon=":material/cancel:")
            if q.get("refs"):
                st.caption("Referências: " + "; ".join(kb.REFERENCIAS[r] for r in q["refs"]).replace("; ", " | "))
            b1, b2, b3 = st.columns([1, 1.4, 1.2])
            if b1.button("Próxima", type="primary", icon=":material/arrow_forward:"):
                st.session_state["quiz_idx"] += 1
                st.session_state["quiz_resp"] = None
                st.rerun()
            if not certo and b2.button("Pedir explicação ao tutor", icon=":material/forum:"):
                st.session_state["pergunta_pendente"] = (
                    f"Errei esta questão do quiz: \"{q['pergunta']}\". Marquei \"{q['alternativas'][resp]}\", "
                    f"mas a correta é \"{q['alternativas'][q['correta']]}\". Explique por que minha escolha está errada."
                )
                st.switch_page("paginas/tutor.py")
            if q["origem"] == "ia" and b3.button("Reportar erro na questão", icon=":material/flag:"):
                ia._registrar({"quando": datetime.now().isoformat(timespec="seconds"), "origem": "quiz_reporte",
                               "questao": q, "comentario": "questão gerada por IA marcada como incorreta pelo estudante"})
                st.toast("Registrado no log de validação.")
