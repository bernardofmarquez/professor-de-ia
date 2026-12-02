"""Explicações determinísticas (modo offline).

Usam os mesmos dados enviados ao modelo de linguagem. Servem de reserva quando
não há chave de API e de referência para conferir o texto gerado pela IA.
"""
from __future__ import annotations


def num(v, casas: int = 2) -> str:
    if v is None:
        return "indefinido"
    s = f"{v:.{casas}f}".replace(".", ",")
    if "," in s:
        s = s.rstrip("0").rstrip(",")
    return s


def conjunto(ctx: dict) -> str:
    termo, x, g = ctx["termo"], ctx["x"], ctx["grau"]
    u = ctx.get("unidade", "")
    linhas = [f"O valor **x = {num(x)} {u}** tem grau de pertinência **{num(g)}** no conjunto **{termo}**.".replace(" **.", "**.")]
    crisp = ctx.get("intervalo_classico")
    if crisp:
        dentro = crisp[0] <= x <= crisp[1]
        linhas.append(
            f"Pela função característica do conjunto ordinário [{num(crisp[0])}, {num(crisp[1])}], o mesmo valor teria "
            f"grau {'1 (membro)' if dentro else '0 (não membro)'}. A função de pertinência generaliza essa função e "
            "substitui a fronteira rígida por uma transição gradual."
        )
    if g >= 0.999:
        linhas.append("O valor tem pertinência total ao conceito.")
    elif g > 0:
        linhas.append("O valor pertence apenas parcialmente ao conceito.")
    else:
        linhas.append("O valor está fora do suporte do conjunto.")
    if ctx.get("suporte"):
        s = ctx["suporte"]
        linhas.append(f"O suporte (onde μ > 0) vai de {num(s[0])} a {num(s[1])}.")
    if ctx.get("alfa") is not None and ctx.get("alfa_corte") is not None:
        cortes = " e ".join(f"de {num(a)} a {num(b)}" for a, b in ctx["alfa_corte"]) or "vazio"
        linhas.append(f"O α-corte para α = {num(ctx['alfa'])} vai {cortes}.")
    if "convexo" in ctx:
        linhas.append("O conjunto é convexo, pois todos os α-cortes são intervalos." if ctx["convexo"]
                      else "O conjunto não é convexo, pois algum α-corte tem mais de um intervalo.")
    linhas.append("O grau mede compatibilidade com o conceito e não é uma probabilidade.")
    return "\n\n".join(linhas)


def operadores(ctx: dict) -> str:
    linhas = [f"A interseção foi feita com a t-norma **{ctx['t_norma']}** e a união com a s-norma **{ctx['s_norma']}**."]
    ax_t = ", ".join(k for k, v in ctx["axiomas_t"].items() if v)
    ax_s = ", ".join(k for k, v in ctx["axiomas_s"].items() if v)
    linhas.append(f"Pela verificação numérica, a t-norma atende {ax_t} e a s-norma atende {ax_s}.")
    linhas.append(
        f"O complemento usado foi o de **{ctx['complemento']}**. "
        + ("Ele atende os axiomas n1 a n4." if all(ctx["axiomas_n"].values()) else
           "Ele não atende todos os axiomas n1 a n4 com este parâmetro.")
    )
    linhas.append(
        f"A t-norma e a s-norma escolhidas {'são' if ctx['dual'] else 'não são'} duais em relação ao complemento "
        "de Zadeh pelas leis de De Morgan."
    )
    return "\n\n".join(linhas)


def complementos(ctx: dict) -> str:
    s, w = ctx["s"], ctx["w"]
    linhas = ["O complemento de Zadeh, N(a) = 1 − a, é o caso particular do complemento de Sugeno com s = 0 e do "
              "complemento de Yager com w = 1."]
    if abs(s) < 1e-9:
        sug = "coincide com o de Zadeh"
    else:
        sug = f"fica {'acima' if s < 0 else 'abaixo'} da reta de Zadeh"
    if abs(w - 1) < 1e-9:
        yag = "coincide com o de Zadeh"
    else:
        yag = f"fica {'acima' if w > 1 else 'abaixo'} da reta de Zadeh"
    linhas.append(f"Com s = {num(s)}, a curva de Sugeno {sug}. Com w = {num(w)}, a curva de Yager {yag}.")
    falhas = [f"{n} ({', '.join(k for k, v in ax.items() if not v)})" for n, ax in ctx["axiomas"].items()
              if not all(ax.values())]
    if falhas:
        linhas.append("A verificação numérica não confirmou todos os axiomas para " + " e ".join(falhas) + ".")
    else:
        linhas.append("A verificação numérica confirma os axiomas n1 a n4 para os três complementos com estes parâmetros.")
    return "\n\n".join(linhas)


def norma(ctx: dict) -> str:
    t = ctx["tipo"] == "t"
    atende = ", ".join(k for k, v in ctx["axiomas"].items() if v)
    linhas = [
        f"A {'t-norma' if t else 's-norma'} **{ctx['nome']}** é um operador de "
        f"{'interseção' if t else 'união'}. Pela verificação numérica ela atende {atende}.",
        ("Toda t-norma fica abaixo do mínimo, por isso a interseção nunca ultrapassa a menor das duas funções."
         if t else "Toda s-norma fica acima do máximo, por isso a união nunca fica abaixo da maior das duas funções."),
    ]
    if not ctx["axiomas"][f"{ctx['tipo']}5"]:
        linhas.append("O operador não é contínuo, o que aparece como saltos no gráfico em x.")
    return "\n\n".join(linhas)


def de_morgan(ctx: dict) -> str:
    pares = ", ".join(f"{t} com {s}" for t, s in ctx["pares"])
    return (f"Com o complemento de Zadeh, os pares duais são {pares}. Em cada par, a t-norma pode ser obtida da "
            "s-norma por T(a, b) = N(S(N(a), N(b))) e vice-versa.")


def composicao(ctx: dict) -> str:
    termos = ", ".join(f"{num(a)} e {num(b)} dão {num(c)}" for a, b, c in ctx["termos"])
    return (
        f"Na composição **{ctx['tipo']}**, o elemento ({ctx['x']}, {ctx['z']}) combina a linha de x em R com a coluna "
        f"de z em S. Para cada y: {termos}. O resultado é o maior desses valores, **{num(ctx['valor'])}**."
    )


def modus_ponens(ctx: dict) -> str:
    return (
        f"A regra é SE x é A ENTÃO y é B e o fato é x é A'. A interseção entre A' e A tem altura máxima "
        f"**w = {num(ctx['w'])}**, atingida em x = {num(ctx['x_w'])}. Pelo modus ponens generalizado, B' é o "
        f"conjunto B recortado na altura w, isto é μ_B'(y) = w ∧ μ_B(y). Quanto mais A' se afasta de A, menor fica w "
        "e mais fraca fica a conclusão."
    )


def mamdani_discreto(ctx: dict) -> str:
    return (
        f"Para cada regra, o grau w é o máximo dos mínimos entre A' e o antecedente. Aqui w1 = {num(ctx['w'][0])} e "
        f"w2 = {num(ctx['w'][1])}. Cada consequente é recortado no seu w: B1' = {ctx['B1']} e B2' = {ctx['B2']}. "
        f"A conclusão é a união, **B' = {ctx['B']}**. O mesmo resultado sai pela composição de A' com a relação "
        "R = R1 ∪ R2."
    )


def modelos(ctx: dict) -> str:
    w1, w2 = ctx["w"]
    return (
        f"As duas regras disparam com w1 = {num(w1)} e w2 = {num(w2)}. "
        f"No modelo de **Mamdani**, os consequentes C1 e C2 são recortados, agregados pelo máximo e defuzzificados, "
        f"o que dá z = {num(ctx['mamdani'])}. "
        f"No modelo de **Sugeno**, cada regra calcula z_i = p_i x + q_i y + r_i ({num(ctx['sugeno_zi'][0])} e "
        f"{num(ctx['sugeno_zi'][1])}) e a saída é a média ponderada, z = {num(ctx['sugeno'])}. "
        f"No modelo de **Tsukamoto**, cada consequente monotônico fornece o z_i em que atinge w_i "
        f"({num(ctx['tsukamoto_zi'][0])} e {num(ctx['tsukamoto_zi'][1])}) e a saída também é a média ponderada, "
        f"z = {num(ctx['tsukamoto'])}."
    )


def inferencia(res: dict) -> str:
    partes = []
    fuzz_txt = []
    for var, graus in res["graus"].items():
        ativos = [f"**{t}** ({num(g)})" for t, g in graus.items() if g > 1e-6]
        fuzz_txt.append(f"{var} = {num(res['entradas'][var])} pertence a " + (" e ".join(ativos) or "nenhum termo"))
    partes.append("**1. Fuzzificação.** " + ". ".join(fuzz_txt) + ".")
    ativas = sorted([a for a in res["ativacoes"] if a["forca"] > 1e-6], key=lambda a: -a["forca"])
    if not ativas:
        partes.append("**2. Regras.** Nenhuma regra disparou, por isso a saída fica indefinida.")
        return "\n\n".join(partes)
    desc = []
    for a in ativas[:3]:
        ants = " e ".join(f"{v} é {t} ({num(g)})" for v, (t, g) in a["antecedentes"].items())
        desc.append(f"regra {a['regra']} ({ants}) com força {num(a['forca'])}, que conclui **{a['consequente']}**")
    partes.append(f"**2. Ativação.** {len(ativas)} de {len(res['ativacoes'])} regras dispararam. As mais fortes são "
                  + ", ".join(desc) + ".")
    partes.append("**3. Implicação e agregação.** Cada consequente é recortado na força da sua regra e os recortes são "
                  "unidos pelo máximo.")
    partes.append(f"**4. Defuzzificação ({res['defuzz']}).** O conjunto agregado vira o valor "
                  f"**{num(res['saida'])} {res['saida_unidade']}** para {res['saida_nome']}.")
    return "\n\n".join(partes)


def parabola(ctx: dict) -> str:
    return (
        f"Com {ctx['n']} funções de pertinência na entrada e defuzzificação por {ctx['defuzz']}, o erro RMS da "
        f"aproximação é {num(ctx['erro_rms'])} e o erro máximo é {num(ctx['erro_max'])}. Em x = 0 o sistema dá "
        f"{num(ctx['y_em_0'])} (o valor exato é 0) e em x = 2 dá {num(ctx['y_em_2'])} (o exato é 4). "
        + ("O centro de gravidade fica no interior da área do conjunto de saída, por isso não alcança os extremos. "
           if ctx["defuzz_chave"] == "centroide" else
           "A média dos máximos acerta os valores nos centros das regras, mas a curva apresenta saltos quando a "
           "regra dominante muda. ")
        + "Aumentar o número de funções de pertinência reduz o erro."
    )


def controle(reg: dict, unidade: str = "m") -> str:
    e, de, du = reg["erro"], reg["variacao_erro"], reg["acao"]
    situacao = "acima da referência" if e > 0.01 else "abaixo da referência" if e < -0.01 else "praticamente na referência"
    tend = "subindo" if de > 0.001 else "descendo" if de < -0.001 else "estável"
    regras = sorted(reg["regras"], key=lambda r: -r[1])[:2]
    regras_txt = " e ".join(f"\"{t}\" (força {num(f)})" for t, f in regras)
    acao = "abriu" if du > 0.001 else "fechou" if du < -0.001 else "manteve"
    return (
        f"No instante t = {num(reg['t'], 1)} s o nível era {num(reg['h'])} {unidade} e a referência "
        f"{num(reg['ref'])} {unidade}, ou seja, o nível estava {situacao} (erro {num(e)} {unidade}) e {tend}. "
        f"As regras mais ativas foram {regras_txt}. Por isso o controlador {acao} a válvula de entrada, que passou de "
        f"{num(reg['u_ant'])} para {num(reg['u'])} de abertura."
    )


def sistema_gerado(spec: dict, avisos: list) -> str:
    ent = ", ".join(f"{e['nome']} ({len(e['termos'])} termos)" for e in spec["entradas"])
    txt = (f"O sistema **{spec.get('nome', '')}** tem as entradas {ent} e a saída {spec['saida']['nome']} com "
           f"{len(spec['saida']['termos'])} termos. A base tem {len(spec['regras'])} regras.")
    if avisos:
        txt += "\n\nO verificador encontrou pontos de atenção: " + " ".join(f"({i + 1}) {a}." for i, a in enumerate(avisos))
    else:
        txt += "\n\nO verificador não encontrou lacunas de cobertura nem regras conflitantes."
    return txt
