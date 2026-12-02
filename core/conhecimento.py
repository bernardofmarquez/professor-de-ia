"""Base de conhecimento revisada.

Perguntas frequentes (tutor offline e material de apoio da IA), banco de
questões do quiz, checkpoints críticos e referências bibliográficas.
"""
from __future__ import annotations

import re
import unicodedata

REFERENCIAS = {
    "jang1997": "JANG, J.-S. R.; SUN, C.-T.; MIZUTANI, E. Neuro-Fuzzy and Soft Computing: A Computational Approach to Learning and Machine Intelligence. Upper Saddle River: Prentice Hall, 1997.",
    "klir1995": "KLIR, G. J.; YUAN, B. Fuzzy Sets and Fuzzy Logic: Theory and Applications. Upper Saddle River: Prentice Hall, 1995.",
    "mendel1995": "MENDEL, J. M. Fuzzy logic systems for engineering: a tutorial. Proceedings of the IEEE, v. 83, n. 3, p. 345-377, 1995.",
    "pedrycz2007": "PEDRYCZ, W.; GOMIDE, F. Fuzzy Systems Engineering: Toward Human-Centric Computing. Hoboken: Wiley-IEEE Press, 2007.",
    "zadeh1965": "ZADEH, L. A. Fuzzy sets. Information and Control, v. 8, p. 338-353, 1965.",
    "skfuzzy": "WARNER, J. et al. scikit-fuzzy: fuzzy logic toolkit for SciPy. Software, versão 0.5.0.",
}

CITACAO_CURTA = {
    "jang1997": "Jang, Sun e Mizutani (1997)",
    "klir1995": "Klir e Yuan (1995)",
    "mendel1995": "Mendel (1995)",
    "pedrycz2007": "Pedrycz e Gomide (2007)",
    "zadeh1965": "Zadeh (1965)",
    "skfuzzy": "scikit-fuzzy",
    "programa": "validador do programa",
}


def _f(pergunta, chaves, resposta, refs):
    return {"pergunta": pergunta, "chaves": chaves, "resposta": resposta, "refs": refs}


FAQ = [
    # ------------------------------------------------------------ Introdução
    _f("O que é um sistema nebuloso?",
       ["sistema nebuloso", "sistemas nebulosos", "fuzzy system", "mapeamento"],
       "Um sistema nebuloso é um mapeamento não linear de um vetor de entrada (características) em um vetor de "
       "saída, capaz de incorporar tanto conhecimento objetivo quanto conhecimento subjetivo. Ele permite capturar "
       "informações imprecisas descritas em linguagem natural e convertê-las para formato numérico.",
       ["jang1997", "mendel1995"]),
    _f("Qual a diferença entre conhecimento objetivo e subjetivo?",
       ["objetivo", "subjetivo", "conhecimento", "especialista", "modelo matematico"],
       "O conhecimento objetivo vem de modelos matemáticos, como o modelo físico de um tanque baseado nas leis da "
       "física. O conhecimento subjetivo vem de especialistas e é expresso em regras linguísticas, como as regras de "
       "um operador que controla a vazão de entrada (\"SE erro é positivo grande ENTÃO ação é fechar muito\"). "
       "Sistemas nebulosos permitem usar os dois no processo de modelagem.",
       ["mendel1995"]),
    _f("O que são as abordagens baseada em modelos e model free?",
       ["abordagem", "model free", "baseada em modelos", "dados", "ajuste"],
       "Na abordagem baseada em modelos, a informação objetiva é um modelo matemático e a subjetiva são afirmações "
       "linguísticas. Na abordagem model free, a informação linguística vem de conhecimento prévio e os parâmetros são "
       "ajustados a partir de dados (ou se usa apenas dados). Os sistemas deste programa seguem a abordagem model free.",
       ["mendel1995", "jang1997"]),
    _f("Para que serve um sistema nebuloso?",
       ["aplicacao", "aplicacoes", "para que serve", "exemplo", "uso", "onde"],
       "As áreas potenciais são agrupamento e classificação de padrões, aproximação de funções, "
       "previsão e controle. Há aplicações consolidadas em controle de processos, eletrodomésticos (máquinas de lavar, "
       "aspiradores, ar-condicionado), automóveis, robótica, sistemas especialistas, previsão de séries temporais, "
       "processamento de imagens e sinais, gestão de energia e de água, agricultura e educação (sistemas tutores "
       "inteligentes).",
       ["jang1997", "pedrycz2007"]),
    _f("Quem criou os conjuntos nebulosos?",
       ["zadeh", "historico", "historia", "criador", "1965", "origem"],
       "O primeiro artigo foi \"Fuzzy Sets\", de L. A. Zadeh, publicado na revista Information and Control em 1965. "
       "Zadeh destacou que classes definidas de forma imprecisa desempenham um papel importante no pensamento humano, "
       "particularmente em reconhecimento de padrões, comunicação de informações e abstração.",
       ["zadeh1965"]),
    # ------------------------------------------------------------ Conjuntos e operadores
    _f("O que é a função característica de um conjunto ordinário?",
       ["funcao caracteristica", "conjunto ordinario", "classico", "crisp", "membro"],
       "Em um conjunto ordinário os elementos se dividem em membros e não membros. A função característica vale 1 se "
       "o elemento pertence ao conjunto e 0 se não pertence.\n\n"
       "$$\\mu_A(x)=\\begin{cases}0 & \\text{se } x\\notin A\\\\ 1 & \\text{se } x\\in A\\end{cases}\\qquad \\mu_A: X\\to\\{0,1\\}$$",
       ["klir1995"]),
    _f("O que é um conjunto nebuloso?",
       ["conjunto nebuloso", "fuzzy set", "pertinencia", "definicao"],
       "É uma extensão da teoria de conjuntos clássica que generaliza a função característica. Cada elemento recebe "
       "um grau de pertinência entre 0 e 1, o que permite modelar numericamente a imprecisão, como em \"números "
       "próximos de 10\", \"pessoas altas\" ou \"temperatura média\".\n\n"
       "$$\\mu_A: X\\to[0,1]$$",
       ["zadeh1965", "klir1995"]),
    _f("Como é a notação de conjuntos nebulosos discretos e contínuos?",
       ["notacao", "discreto", "continuo", "somatorio", "integral", "barra"],
       "Para um universo discreto escreve-se A = Σ μ_A(x_i)/x_i e para um contínuo A = ∫ μ_A(x)/x. O somatório e a "
       "integral não representam soma nem integral, apenas a lista de pares elemento e grau. Exemplos: "
       "\"cidades próximas de Belo Horizonte\" = 0,1/Fortaleza + 0,3/Brasília + 0,6/Vitória + 0,8/Varginha + 1/Contagem "
       "e \"idade próxima de 50\" com μ(x) = 1/(1 + ((x − 50)/10)^4).",
       ["jang1997"]),
    _f("Grau de pertinência é a mesma coisa que probabilidade?",
       ["probabilidade", "chance", "incerteza", "aleatorio"],
       "Não. O grau de pertinência indica o quanto um elemento é compatível com um conceito impreciso, como "
       "\"pessoa alta\". Ele não mede a chance de um evento acontecer. Por isso os graus de um mesmo elemento em "
       "conjuntos diferentes, como \"baixo\", \"médio\" e \"alto\", não precisam somar 1.",
       ["klir1995"]),
    _f("Quais funções de pertinência são mais usadas?",
       ["funcao de pertinencia", "triangular", "trapezoidal", "gaussiana", "sino", "sigmoidal", "trimf", "trapmf", "gaussmf"],
       "As mais utilizadas são triangular trimf(x,[a b c]), trapezoidal trapmf(x,[a b c d]), gaussiana "
       "gaussmf(x,[σ c]), sino generalizada gbellmf(x,[a b c]) e sigmoidal sigmf(x,[a c]), com os parâmetros na mesma "
       "ordem do Fuzzy Logic Toolbox do MATLAB.",
       ["jang1997"]),
    _f("O que é um conjunto nebuloso singleton?",
       ["singleton", "unico ponto", "suporte unico"],
       "É um conjunto cujo suporte é um único ponto em X, com valor de pertinência igual a 1. Exemplo: "
       "\"igual a 10\".",
       ["jang1997"]),
    _f("Quando um conjunto nebuloso é convexo?",
       ["convexo", "convexidade", "alfa", "alpha"],
       "Um conjunto nebuloso é convexo se e somente se μ_A(λx_1 + (1 − λ)x_2) ≥ min(μ_A(x_1), μ_A(x_2)). De forma "
       "equivalente, se todos os seus α-cortes forem convexos, o conjunto é convexo.",
       ["jang1997"]),
    _f("O que são suporte e α-corte?",
       ["suporte", "alfa corte", "alpha cut", "alfa-corte", "nivel"],
       "O suporte é o conjunto dos elementos com pertinência maior que zero. O α-corte é o conjunto ordinário dos "
       "elementos com pertinência pelo menos α, A_α = {x | μ_A(x) ≥ α}.",
       ["jang1997"]),
    _f("O que é dependência de contexto e partição nebulosa?",
       ["contexto", "particao", "proximos de 2", "dependencia"],
       "O mesmo conceito pode ter funções de pertinência diferentes conforme o contexto, como as várias formas de "
       "\"números próximos de 2\". Na partição nebulosa de uma variável (por exemplo temperatura "
       "muito baixa, baixa, média, alta e muito alta) os termos se sobrepõem, enquanto na partição clássica os "
       "intervalos têm fronteiras rígidas.",
       ["jang1997"]),
    _f("Quando um conjunto nebuloso é subconjunto de outro?",
       ["subconjunto", "contido", "inclusao"],
       "A é subconjunto de B se a pertinência em A nunca supera a pertinência em B.\n\n"
       "$$A\\subseteq B \\iff \\mu_A(x)\\le\\mu_B(x)\\ \\ \\forall x$$",
       ["zadeh1965", "klir1995"]),
    _f("Quais são os operadores de Zadeh?",
       ["zadeh", "operadores padrao", "uniao", "intersecao", "complemento", "max", "min"],
       "São os operadores padrão: complemento 1 − μ_A(x), união pelo máximo e interseção pelo mínimo. Eles não são os "
       "únicos possíveis. Operadores de interseção são t-normas e operadores de união são t-conormas (s-normas). Com os "
       "operadores de Zadeh, a união de um conjunto com o seu complemento não cobre todo o universo.",
       ["zadeh1965"]),
    _f("Quais são os axiomas do complemento nebuloso e os exemplos mais usados?",
       ["complemento", "complemento de sugeno", "yager", "axioma", "n1", "n2", "n4"],
       "Axiomas: n1 N(0) = 1 e N(1) = 0, n2 N(a) ≥ N(b) se a ≤ b, n3 N contínua (opcional) e n4 N(N(a)) = a (opcional). "
       "Exemplos: Zadeh N(a) = 1 − a, Sugeno N(a) = (1 − a)/(1 + sa) com s ∈ (−1, ∞) e Yager N(a) = (1 − a^w)^(1/w) com "
       "w ∈ (0, ∞). Com s = 0 ou w = 1 os dois recaem no complemento de Zadeh.",
       ["klir1995", "jang1997"]),
    _f("O que é uma t-norma?",
       ["t-norma", "tnorma", "intersecao", "produto", "drastico", "limitado", "t1", "t6"],
       "É o operador de interseção nebulosa. Uma t-norma atende os axiomas t1 a t4 (contorno, monotonicidade, "
       "comutatividade e associatividade). t5 (continuidade) e t6 (idempotência) são opcionais. Exemplos: mínimo "
       "(t1-t6), produto (t1-t5), produto limitado max(0, a + b − 1) (t1-t5) e produto drástico (t1-t4).",
       ["klir1995", "jang1997"]),
    _f("O que é uma s-norma?",
       ["s-norma", "snorma", "t-conorma", "uniao", "soma probabilistica", "soma limitada", "soma drastica"],
       "É o operador de união nebulosa, também chamado t-conorma. Atende os axiomas s1 a s4, com s5 (continuidade) e "
       "s6 (idempotência) opcionais. Exemplos: máximo (s1-s6), soma probabilística a + b − ab (s1-s5), soma limitada "
       "min(1, a + b) (s1-s5) e soma drástica (s1-s4).",
       ["klir1995", "jang1997"]),
    _f("O que dizem as leis de De Morgan para conjuntos nebulosos?",
       ["de morgan", "dual", "dualidade"],
       "Uma t-norma T e uma s-norma S são duais em relação a um complemento N se e somente se "
       "T(a,b) = N(S(N(a), N(b))) e S(a,b) = N(T(N(a), N(b))). Por exemplo, o produto e a soma probabilística são "
       "duais em relação ao complemento de Zadeh.",
       ["klir1995", "jang1997"]),
    # ------------------------------------------------------------ Relações e inferência
    _f("O que é uma relação nebulosa?",
       ["relacao nebulosa", "relacao", "proximo de", "muito maior"],
       "É um conjunto nebuloso definido no produto cartesiano U × V. Representa o grau de presença ou ausência de "
       "associação entre elementos, como \"x é próximo de y\", com μ_R(x,y) = max{(5 − |x − y|)/5, 0}, ou \"x é muito "
       "maior que y\". União, interseção e complemento também valem para relações.",
       ["jang1997", "klir1995"]),
    _f("Como funciona a composição de relações nebulosas?",
       ["composicao", "max-min", "max-produto", "max-estrela", "maxmin"],
       "Na composição R∘S, cada elemento é o máximo, sobre y, da combinação de μ_R(x,y) com μ_S(y,z). Na composição "
       "max-min a combinação é o mínimo, na max-produto é o produto e na max-estrela é uma t-norma qualquer.\n\n"
       "$$\\mu_{R\\circ S}(x,z)=\\max_y\\,[\\mu_R(x,y)\\wedge\\mu_S(y,z)]$$",
       ["jang1997", "klir1995"]),
    _f("O que é uma variável linguística?",
       ["variavel linguistica", "termo", "modificador", "muito", "mais ou menos", "negacao"],
       "É uma variável que assume valores linguísticos (novo, velho, quente, frio), e cada valor linguístico é um "
       "conjunto nebuloso. No exemplo da idade há termos primários (novo, meia-idade, velho), negação (não) e "
       "modificadores (muito, mais ou menos). Em Jang et al., \"muito\" é a concentração μ² e \"mais ou menos\" é a "
       "dilatação μ^0,5.",
       ["jang1997"]),
    _f("O que é uma regra nebulosa SE-ENTÃO?",
       ["regra", "se entao", "antecedente", "consequente", "proposicao"],
       "Uma proposição nebulosa atribui um valor linguístico a uma variável (\"a pressão é alta\"). A regra SE x é A "
       "ENTÃO y é B tem antecedente \"x é A\" e consequente \"y é B\", e é representada por uma relação nebulosa "
       "μ_{A→B}(x,y) = f(μ_A(x), μ_B(y)).",
       ["jang1997"]),
    _f("O que é o modus ponens generalizado?",
       ["modus ponens", "raciocinio", "aproximado", "fato", "a linha"],
       "É a base do raciocínio nebuloso (raciocínio aproximado). Dada a regra SE x é A ENTÃO y é B e o fato x é A' "
       "(próximo de A), conclui-se y é B', com B' = A' ∘ (A → B). Usando o mínimo:\n\n"
       "$$\\mu_{B'}(y)=\\max_x\\,[\\mu_{A'}(x)\\wedge\\mu_A(x)]\\wedge\\mu_B(y)=w\\wedge\\mu_B(y)$$",
       ["jang1997"]),
    _f("Como fica o raciocínio com vários antecedentes e várias regras?",
       ["multiplos antecedentes", "varias regras", "multiplas regras", "w1", "agregacao"],
       "Com dois antecedentes, cada um gera um grau (w_1 e w_2) e a força da regra é w_1 ∧ w_2. Com várias regras, "
       "cada regra produz uma conclusão parcial e a conclusão final é a união delas, C' = C_1' ∪ C_2'.",
       ["jang1997"]),
    _f("Como funciona o modelo de Mamdani?",
       ["mamdani", "linguistico", "inferencia"],
       "É o modelo nebuloso linguístico. Os consequentes são conjuntos nebulosos (\"Então Z é C1\"). Cada regra recorta "
       "seu consequente na força de disparo, as conclusões são agregadas pelo máximo e o resultado é defuzzificado, por "
       "exemplo pelo centro de gravidade.",
       ["jang1997", "mendel1995"]),
    _f("Como funciona o modelo de Sugeno?",
       ["sugeno", "funcional", "tsk", "media ponderada", "linear"],
       "É o modelo nebuloso funcional. Os consequentes são funções das entradas, como Z_1 = p_1 X + q_1 Y + r_1. A saída "
       "é a média ponderada das saídas das regras pelas forças de disparo.\n\n"
       "$$z=\\frac{w_1 z_1 + w_2 z_2}{w_1 + w_2}$$",
       ["jang1997"]),
    _f("Como funciona o modelo de Tsukamoto?",
       ["tsukamoto", "monotonica", "monotonico"],
       "No modelo de Tsukamoto os consequentes são conjuntos nebulosos com funções de pertinência monotônicas. Cada "
       "regra produz o valor z_i em que o consequente atinge a força de disparo w_i, e a saída é a média ponderada "
       "dos z_i.",
       ["jang1997"]),
    _f("Qual a diferença entre os modelos de Mamdani, Sugeno e Tsukamoto?",
       ["diferenca", "mamdani", "sugeno", "tsukamoto", "comparar", "modelos"],
       "Os três usam os mesmos antecedentes e mudam o consequente. No modelo de Mamdani (linguístico) os consequentes "
       "são conjuntos nebulosos, recortados pela força de cada regra, agregados pelo máximo e defuzzificados, por "
       "exemplo pelo centro de gravidade. No modelo de Sugeno (funcional) cada consequente é uma função das entradas, "
       "como z = px + qy + r, e a saída é a média ponderada dos z_i pelas forças w_i, sem defuzzificação. No modelo de "
       "Tsukamoto os consequentes são funções de pertinência monotônicas, cada regra fornece o z_i em que o consequente "
       "atinge w_i e a saída também é a média ponderada.",
       ["jang1997"]),
    _f("Como funciona a defuzzificação?",
       ["defuzzificacao", "defuzz", "centro de gravidade", "centroide", "media dos maximos"],
       "A defuzzificação converte o conjunto nebuloso de saída em um número. No centro de gravidade:\n\n"
       "$$z=\\frac{\\sum_i z_i\\,C(z_i)}{\\sum_i C(z_i)}$$\n\n"
       "Na média dos máximos, a saída é a média dos pontos de maior pertinência. Na aproximação de y = x², "
       "os dois métodos dão curvas diferentes.",
       ["jang1997", "mendel1995"]),
    _f("Como um sistema nebuloso aproxima a função y = x²?",
       ["x2", "x²", "parabola", "aproximacao", "toolbox", "matlab"],
       "Um sistema de Mamdani com entrada x em [−2, 2] e saída y usa funções gaussianas na entrada e uma regra para "
       "cada termo de x, como SE x é A1 ENTÃO y é B3. A curva de saída em função de x é a superfície de mapeamento. "
       "Com mais funções na entrada a aproximação melhora, e o método de defuzzificação muda o formato da curva. "
       "O mesmo projeto pode ser feito no Fuzzy Logic Toolbox do MATLAB.",
       ["jang1997"]),
    _f("Como funciona o controle de nível do tanque?",
       ["controle", "nivel", "tanque", "valvula", "operador", "erro"],
       "O nível h(t) de um tanque é controlado pela válvula de entrada, com erro e(t) = h(t) − h_ref(t). O conhecimento "
       "objetivo é o modelo físico A dH/dt + C_d a √(2gH) = Q_i. O conhecimento subjetivo são as regras do operador, "
       "como SE erro é positivo grande ENTÃO ação é \"fechar muito\", SE erro é negativo grande ENTÃO ação é \"abrir "
       "muito\" e SE erro é próximo de zero ENTÃO ação é \"manter\".",
       ["pedrycz2007", "mendel1995"]),
]


def _normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(c for c in texto if not unicodedata.combining(c))


_VAZIAS = {"o", "a", "os", "as", "um", "uma", "de", "do", "da", "dos", "das", "e", "que", "qual", "quais", "como",
           "para", "por", "em", "no", "na", "nos", "nas", "se", "ao", "com", "sobre", "entre", "isso", "esse", "essa"}


def buscar_faq(pergunta: str, n: int = 1):
    """Recupera as entradas mais próximas por palavras-chave e por semelhança com a pergunta cadastrada."""
    q = _normalizar(pergunta)
    palavras = set(re.findall(r"[a-z0-9\-²]+", q))
    pontuados = []
    for item in FAQ:
        pontos = 0.0
        for chave in item["chaves"]:
            ck = _normalizar(chave)
            if " " in ck:
                pontos += 2 if ck in q else 0
            elif ck in palavras or any(p.startswith(ck) for p in palavras if len(ck) >= 5):
                pontos += 1
        if pontos:
            comuns = (set(re.findall(r"[a-z0-9\-²]+", _normalizar(item["pergunta"]))) & palavras) - _VAZIAS
            pontos += 0.5 * len(comuns)
        pontuados.append((pontos, item))
    pontuados.sort(key=lambda p: -p[0])
    return [(p, item) for p, item in pontuados[:n] if p > 0]


# ----------------------------------------------------------------------
# Banco de questões
# ----------------------------------------------------------------------

REFS_DO_CONCEITO = {"Introdução": ("mendel1995",), "Conjuntos nebulosos": ("jang1997",), "Operadores": ("klir1995",),
                    "Relações": ("klir1995",), "Inferência": ("jang1997",)}


def _q(conceito, pergunta, alternativas, correta, explicacao, refs=None):
    return {"conceito": conceito, "pergunta": pergunta, "alternativas": alternativas, "correta": correta,
            "explicacao": explicacao, "refs": list(refs or REFS_DO_CONCEITO[conceito])}


QUIZ = [
    _q("Conjuntos nebulosos",
       "Qual a diferença entre a função característica e a função de pertinência?",
       ["A característica vale 0 ou 1 e a de pertinência assume valores em [0, 1].",
        "A característica é contínua e a de pertinência é discreta.",
        "As duas são iguais, só mudam de nome.",
        "A de pertinência só vale para universos discretos."],
       0, "A função de pertinência generaliza a função característica, que só assume 0 (não membro) ou 1 (membro)."),
    _q("Conjuntos nebulosos",
       "Na notação A = 0,1/Fortaleza + 0,3/Brasília + 1/Contagem, o que significam \"+\" e \"/\"?",
       ["Uma soma e uma divisão.",
        "A lista dos pares grau de pertinência e elemento, sem soma nem divisão.",
        "A média dos graus de pertinência.",
        "A probabilidade de cada cidade."],
       1, "Na notação de conjuntos discretos, o somatório e a barra não representam soma nem divisão."),
    _q("Conjuntos nebulosos",
       "O que é um conjunto nebuloso singleton?",
       ["Um conjunto com um único termo linguístico.",
        "Um conjunto cujo suporte é um único ponto, com pertinência igual a 1.",
        "Um conjunto vazio.",
        "Um conjunto convexo qualquer."],
       1, "Exemplo: \"igual a 10\" tem pertinência 1 em x = 10 e 0 nos demais pontos."),
    _q("Conjuntos nebulosos",
       "Quando um conjunto nebuloso é convexo?",
       ["Quando todos os seus α-cortes são convexos.",
        "Quando sua altura é 1.",
        "Quando a soma dos graus é 1.",
        "Quando é simétrico."],
       0, "Equivalente a μ_A(λx₁ + (1 − λ)x₂) ≥ min(μ_A(x₁), μ_A(x₂))."),
    _q("Operadores",
       "O complemento de Sugeno N(a) = (1 − a)/(1 + sa) com s = 0 equivale a qual complemento?",
       ["Yager com w = 0", "Zadeh", "Produto drástico", "Nenhum"],
       1, "Com s = 0 fica N(a) = 1 − a, o complemento de Zadeh. O mesmo vale para Yager com w = 1."),
    _q("Operadores",
       "Qual t-norma atende também o axioma t6 (idempotência, T(a,a) = a)?",
       ["Produto", "Produto limitado", "Mínimo", "Produto drástico"],
       2, "O mínimo atende t1-t6. Produto e produto limitado atendem t1-t5 e o produto drástico t1-t4."),
    _q("Operadores",
       "Por que o produto drástico atende só os axiomas t1-t4?",
       ["Porque não é comutativo.",
        "Porque não é contínuo nem idempotente.",
        "Porque não é associativo.",
        "Porque T(a,1) ≠ a."],
       1, "Ele vale a se b = 1, b se a = 1 e 0 nos demais casos, o que gera saltos (falha t5) e T(a,a) = 0 para a < 1 (falha t6)."),
    _q("Operadores",
       "Quanto vale a soma probabilística S(a, b) para a = 0,6 e b = 0,5?",
       ["1,1", "0,8", "0,3", "0,6"],
       1, "S(a,b) = a + b − ab = 0,6 + 0,5 − 0,3 = 0,8."),
    _q("Operadores",
       "Em relação ao complemento de Zadeh, qual t-norma é dual da soma probabilística?",
       ["Mínimo", "Produto", "Produto limitado", "Produto drástico"],
       1, "T(a,b) = 1 − S(1 − a, 1 − b) = 1 − [(1 − a) + (1 − b) − (1 − a)(1 − b)] = ab."),
    _q("Operadores",
       "Com os operadores de Zadeh, quanto vale μ_{A∪Ā}(x) quando μ_A(x) = 0,4?",
       ["1,0", "0,4", "0,6", "0,24"],
       2, "O complemento vale 0,6 e a união pelo máximo fica com o maior valor entre 0,4 e 0,6, que é 0,6. A lei do terceiro excluído não vale."),
    _q("Relações",
       "Com μ_R1(1, y) = (0,6, 0,1, 0,4) e μ_R2(y, 1) = (0,1, 0,7, 0,9) para y = 1, 4 e 9, quanto vale "
       "μ_{R1∘R2}(1, 1) pela composição max-min?",
       ["0,1", "0,4", "0,6", "0,9"],
       1, "Os mínimos ao longo de y são 0,1 (entre 0,6 e 0,1), 0,1 (entre 0,1 e 0,7) e 0,4 (entre 0,4 e 0,9). O maior deles é 0,4."),
    _q("Relações",
       "Na relação \"x é próximo de y\" com μ_R(x, y) = max{(5 − |x − y|)/5, 0}, quanto vale μ_R(4, 6)?",
       ["0,2", "0,4", "0,6", "1"],
       2, "|4 − 6| = 2, então μ_R(4, 6) = (5 − 2)/5 = 0,6."),
    _q("Relações",
       "Como se calcula o elemento (x, z) da composição max-produto R∘S?",
       ["máx_y [μ_R(x, y) · μ_S(y, z)]",
        "máx_y [μ_R(x, y) ∧ μ_S(y, z)]",
        "mín_y [μ_R(x, y) · μ_S(y, z)]",
        "soma em y de μ_R(x, y) · μ_S(y, z)"],
       0, "Na composição max-produto, o mínimo da max-min é trocado pelo produto. O resultado é o máximo, ao longo de y, "
          "dos produtos."),
    _q("Inferência",
       "No modus ponens generalizado com a regra SE x é A ENTÃO y é B e o fato x é A', como se obtém o grau w?",
       ["w = μ_A(x) no ponto médio de A'",
        "w = máx_x [μ_A'(x) ∧ μ_A(x)]",
        "w = μ_B(y)",
        "w = 1 − μ_A'(x)"],
       1, "Depois, μ_B'(y) = w ∧ μ_B(y), ou seja, B é recortado na altura w."),
    _q("Inferência",
       "No exercício de Mamdani da página Raciocínio e inferência (A' = 0,5/x1 + 0,4/x2 + 0,8/x3), qual é a conclusão B'?",
       ["0,3/y1 + 0,8/y2", "0,5/y1 + 0,5/y2", "0,7/y1 + 0,7/y2", "0,8/y1 + 0,8/y2"],
       1, "Os mínimos com A' dão w1 = 0,5 e w2 = 0,5. Recortando, B1' = 0,3/y1 + 0,5/y2 e B2' = 0,5/y1 + 0,5/y2. A união dá 0,5/y1 + 0,5/y2."),
    _q("Inferência",
       "Qual característica define o modelo de Sugeno?",
       ["Consequentes como funções das entradas, por exemplo z = px + qy + r, e saída por média ponderada.",
        "Consequentes monotônicos e defuzzificação pelo centroide.",
        "Ausência de regras SE-ENTÃO.",
        "Uso exclusivo de funções gaussianas."],
       0, "O modelo funcional (Sugeno) combina as saídas z_i das regras pela média ponderada pelas forças w_i."),
    _q("Inferência",
       "O que distingue o modelo de Tsukamoto?",
       ["Consequentes com funções de pertinência monotônicas.",
        "Consequentes lineares nas entradas.",
        "Não usa defuzzificação nem média ponderada.",
        "Só aceita uma regra."],
       0, "Cada regra fornece o z_i em que o consequente monotônico atinge w_i, e a saída é a média ponderada."),
    _q("Inferência",
       "Na variável linguística idade, qual operação corresponde ao modificador \"muito\" em Jang et al.?",
       ["μ^0,5 (dilatação)", "μ² (concentração)", "1 − μ (negação)", "2μ"],
       1, "\"Muito novo\" concentra o termo novo (μ²). \"Mais ou menos\" é a dilatação μ^0,5.", ("jang1997",)),
    _q("Introdução",
       "Qual abordagem usa conhecimento linguístico prévio e ajusta os parâmetros a partir de dados?",
       ["Baseada em modelos", "Model free", "Somente regras de especialistas, sem dados", "Controle clássico"],
       1, "Model free: informação linguística de conhecimento prévio e ajuste fino de parâmetros a partir de dados."),
    _q("Introdução",
       "No controle de nível de um tanque, o que representa o conhecimento subjetivo?",
       ["O modelo A dH/dt + C_d a √(2gH) = Q_i",
        "As regras do operador, como SE erro é positivo grande ENTÃO fechar muito",
        "A medição do nível",
        "A válvula de saída"],
       1, "O modelo físico é conhecimento objetivo. As regras linguísticas do operador são conhecimento subjetivo."),
]


# ----------------------------------------------------------------------
# Checkpoints críticos (erros frequentes de explicações geradas por IA)
# ----------------------------------------------------------------------
CHECKPOINTS = [
    {"conceito": "Grau de pertinência", "erro_comum": "Tratar o grau como probabilidade (\"70 % de chance\").",
     "correto": "O grau indica compatibilidade com um conceito impreciso, não chance.", "ref": "klir1995",
     "como_verificamos": "Regra fixa no prompt de sistema e revisão das respostas registradas no log."},
    {"conceito": "Notação discreta", "erro_comum": "Ler Σ μ(x_i)/x_i como soma ou divisão.",
     "correto": "É só a lista dos pares grau/elemento.", "ref": "jang1997",
     "como_verificamos": "Aba Notação, que monta a expressão a partir da tabela de graus."},
    {"conceito": "Axiomas das t-normas", "erro_comum": "Dizer que toda t-norma é contínua e idempotente.",
     "correto": "t5 e t6 são opcionais. Só o mínimo atende t1-t6. O produto drástico atende só t1-t4.", "ref": "klir1995",
     "como_verificamos": "Verificação numérica dos axiomas de cada operador, comparada com o resultado esperado."},
    {"conceito": "Complementos", "erro_comum": "Trocar os domínios dos parâmetros de Sugeno e Yager.",
     "correto": "Sugeno usa s ∈ (−1, ∞) e Yager usa w ∈ (0, ∞).", "ref": "klir1995",
     "como_verificamos": "Os controles da página limitam os parâmetros a esses domínios."},
    {"conceito": "Terceiro excluído", "erro_comum": "Afirmar que A ∪ Ā = X também com os operadores de Zadeh.",
     "correto": "max(μ, 1 − μ) pode ser menor que 1 (vale 0,5 onde μ = 0,5).", "ref": "klir1995",
     "como_verificamos": "Gráfico de complemento e união na aba Operadores."},
    {"conceito": "Modus ponens generalizado", "erro_comum": "Calcular w só com o valor central do fato A'.",
     "correto": "w = máx_x [μ_A'(x) ∧ μ_A(x)], o ponto mais alto da interseção entre A' e A.", "ref": "jang1997",
     "como_verificamos": "Gráfico da interseção e do recorte de B na página Raciocínio e inferência."},
    {"conceito": "Sugeno e Tsukamoto", "erro_comum": "Dizer que Sugeno ou Tsukamoto usam o centroide.",
     "correto": "Os dois usam média ponderada pelas forças das regras.", "ref": "jang1997",
     "como_verificamos": "Comparação dos três modelos com as mesmas entradas."},
    {"conceito": "Defuzzificação", "erro_comum": "Supor que o centroide alcança os extremos da saída.",
     "correto": "O centroide fica no interior da área. Na aproximação de y = x² a saída não chega a 4.", "ref": "mendel1995",
     "como_verificamos": "Aba Aproximação de y = x², com erro máximo e valores nas extremidades."},
    {"conceito": "Cálculos", "erro_comum": "IA errar contas de fuzzificação e defuzzificação ao explicar.",
     "correto": "Os números vêm do motor do programa, conferido contra o scikit-fuzzy. A IA só explica.", "ref": "skfuzzy",
     "como_verificamos": "Teste cruzado automático nesta página."},
    {"conceito": "Sistemas gerados por IA", "erro_comum": "Regras com termos inexistentes, parâmetros fora de ordem ou lacunas de cobertura.",
     "correto": "O JSON gerado passa por validação e os erros voltam para a IA corrigir.", "ref": "programa",
     "como_verificamos": "Validador do Gerador de exemplos."},
]
