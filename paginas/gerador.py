import json

import streamlit as st

import ui
from core import explicacoes, ia
from core.biblioteca import SISTEMAS, escolher_offline
from core.motor import SistemaFuzzy, validar_spec

st.title("Gerador de exemplos")
st.caption("Descreva um problema e a IA propõe um sistema nebuloso completo. Um validador confere o resultado antes de usá-lo.")


SUGESTOES = [
    "controle de temperatura de um forno industrial",
    "máquina de lavar roupas",
    "irrigação automática de uma horta",
    "troca de marchas de uma transmissão automática",
    "velocidade de um robô que desvia de obstáculos",
    "avaliação de risco de crédito",
]


def _sugestao():
    if st.session_state.get("ger_pills"):
        st.session_state["ger_pedido"] = st.session_state["ger_pills"]


origem = st.session_state.pop("ger_origem", None)
if origem:
    st.info(f"Área de aplicação trazida da página Introdução e aplicações: **{origem}**. Ajuste o pedido se quiser e "
            "clique em Gerar sistema.", icon=":material/arrow_forward:")
st.pills("Sugestões de áreas de aplicação", SUGESTOES, key="ger_pills", on_change=_sugestao)
pedido = st.text_input("Problema a modelar", key="ger_pedido", placeholder="ex.: controle de temperatura de uma estufa de mudas")

if st.button("Gerar sistema", type="primary", icon=":material/auto_awesome:", disabled=not pedido):
    tentativas = []
    if ui.ia_ativa():
        mensagens = [{"role": "user", "content": f"Projete um sistema nebuloso para: {pedido}"}]
        melhor = None
        for n in range(3):
            with st.spinner(f"Tentativa {n + 1}: gerando e validando..."):
                try:
                    bruto = ia.gerar(ui.cfg_ia(), mensagens, sistema=ia.PROMPT_GERADOR, json_saida=True, origem="gerador")
                except ia.IAErro as exc:
                    st.error(str(exc))
                    break
                try:
                    spec = ia.extrair_json(bruto)
                    erros, avisos = validar_spec(spec)
                except Exception as exc:  # noqa: BLE001 (JSON malformado ou estrutura inesperada)
                    spec, erros, avisos = None, [f"JSON inválido ou fora do formato: {exc}"], []
            tentativas.append({"erros": erros, "avisos": avisos})
            if not erros:
                melhor = (spec, avisos)
            graves = [a for a in avisos if "lacuna" in a or "incompleta" in a or "conclusões diferentes" in a]
            if not erros and not graves:
                break
            problemas = erros + graves
            mensagens += [
                {"role": "assistant", "content": bruto},
                {"role": "user", "content": "O validador do programa encontrou estes problemas:\n- " + "\n- ".join(problemas)
                 + "\nDevolva o JSON completo corrigido, no mesmo formato."},
            ]
        if melhor:
            st.session_state["ger_resultado"] = {"spec": melhor[0], "avisos": melhor[1], "tentativas": tentativas,
                                                 "fonte": f"Gerado por IA ({ia.ultimo_modelo or ui.cfg_ia()['modelo']})"}
        elif tentativas:
            st.session_state["ger_resultado"] = None
            st.error("A IA não produziu um sistema válido em 3 tentativas. Os problemas da última tentativa foram: "
                     + "; ".join(tentativas[-1]["erros"]).replace(";", ","))
    else:
        chave = escolher_offline(pedido)
        spec = json.loads(json.dumps(SISTEMAS[chave]))
        spec["justificativa"] = ("Modo offline. Sem IA configurada, o programa escolheu o exemplo revisado da biblioteca "
                                 "mais próximo do pedido pelas palavras-chave.")
        _, avisos = validar_spec(spec)
        st.session_state["ger_resultado"] = {"spec": spec, "avisos": avisos, "tentativas": [],
                                             "fonte": "Modo offline (exemplo da biblioteca)"}

with st.expander("Ou cole/edite um sistema em JSON e valide"):
    base = st.session_state.get("ger_resultado") or {"spec": SISTEMAS["climatizacao"]}
    texto = st.text_area("JSON do sistema", json.dumps(base["spec"], ensure_ascii=False, indent=1), height=300)
    if st.button("Validar e usar este JSON"):
        try:
            spec = json.loads(texto)
            erros, avisos = validar_spec(spec)
            if erros:
                st.error("Erros encontrados:\n- " + "\n- ".join(erros))
            else:
                st.session_state["ger_resultado"] = {"spec": spec, "avisos": avisos, "tentativas": [], "fonte": "JSON editado manualmente"}
                st.rerun()
        except json.JSONDecodeError as exc:
            st.error(f"JSON inválido: {exc}")

res = st.session_state.get("ger_resultado")
if not res:
    st.info("Escolha uma sugestão ou descreva um problema e clique em Gerar sistema.", icon=":material/lightbulb:")
    st.stop()

spec = res["spec"]
sis = SistemaFuzzy(spec)
st.divider()
st.subheader(spec.get("nome", "Sistema gerado"))
st.caption(res["fonte"])
st.markdown(ia.virgula_decimal(spec.get("descricao", "")))
if spec.get("justificativa"):
    with st.container(border=True):
        st.markdown("**Justificativa do projeto**")
        st.markdown(ia.virgula_decimal(spec["justificativa"]))

st.markdown("##### Checkpoint de validação")
if res["tentativas"]:
    for i, t in enumerate(res["tentativas"], 1):
        if t["erros"]:
            st.markdown(f":red[Tentativa {i}: {len(t['erros'])} erro(s) devolvido(s) à IA.] " + " ".join(f"`{e}`" for e in t["erros"][:4]))
        elif t["avisos"]:
            st.markdown(f":orange[Tentativa {i}: estrutura válida, {len(t['avisos'])} aviso(s).]")
        else:
            st.markdown(f":green[Tentativa {i}: aprovada sem avisos.]")
verificacoes = [
    "estrutura JSON e campos obrigatórios",
    "parâmetros ordenados e coerentes com o tipo de função",
    "cobertura do universo de cada variável",
    "regras citam apenas variáveis e termos existentes",
    "regras conflitantes (mesmo antecedente, conclusões diferentes)",
    "completude da base de regras (amostragem do espaço de entradas)",
]
c1, c2 = st.columns(2)
c1.markdown("\n".join(f"- :material/check: {v}" for v in verificacoes))
with c2:
    if res["avisos"]:
        for a in res["avisos"]:
            st.warning(a, icon=":material/warning:")
    else:
        st.success("Nenhum aviso. Sistema aprovado em todos os itens.", icon=":material/verified:")

st.markdown("##### Variáveis")
todas = sis.entradas + [sis.saida]
cols = st.columns(min(len(todas), 4))
for i, v in enumerate(todas):
    with cols[i % len(cols)]:
        st.plotly_chart(ui.fig_variavel(v, altura=230), key=f"ger_var_{i}")

st.markdown("##### Experimente")
valores = {}
cols = st.columns(len(sis.entradas))
for col, e in zip(cols, sis.entradas):
    lo, hi = map(float, e["universo"])
    valores[e["nome"]] = col.slider(f"{e['nome']} ({e.get('unidade', '')})", lo, hi, (lo + hi) / 2, (hi - lo) / 200,
                                    key=f"ger_{e['nome']}")
r = sis.inferir(valores)
c1, c2 = st.columns([1, 3])
c1.metric(f"{sis.saida['nome']} ({sis.saida.get('unidade', '')})", explicacoes.num(r["saida"]))
with c2:
    st.dataframe(ui.tabela_regras(sis, [a["forca"] for a in r["ativacoes"]]), hide_index=True, height=260,
                 column_config={"força": st.column_config.ProgressColumn("força", min_value=0.0, max_value=1.0, format="%.2f")})

b1, b2, _ = st.columns([1.3, 1, 2])
if b1.button("Abrir passo a passo no Sistema de inferência", icon=":material/account_tree:"):
    st.session_state["sistema_gerado"] = spec
    st.session_state["inf_sistema"] = "gerado"
    st.switch_page("paginas/inferencia.py")
b2.download_button("Baixar JSON", json.dumps(spec, ensure_ascii=False, indent=2), file_name="sistema_fuzzy.json",
                   mime="application/json")

ui.explicacao(
    "sistema_gerado",
    "Explique o sistema gerado para um estudante e avalie criticamente se as funções de pertinência e as regras "
    "são coerentes com o domínio. Aponte uma melhoria possível.",
    {"sistema": spec, "avisos_do_validador": res["avisos"], "exemplo": {"entradas": r["entradas"], "saida": r["saida"]}},
    lambda: explicacoes.sistema_gerado(spec, res["avisos"]),
    rotulo="Revisar com IA",
)
