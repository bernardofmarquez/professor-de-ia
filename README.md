# Professor de IA: Sistemas Fuzzy Explicados por Inteligência Artificial Generativa

Trabalho final da disciplina Sistemas Nebulosos (UFMG, 2026/2). Formato escolhido: **programa computacional interativo** (tutor virtual com explicações adaptativas).

Alunos: Bernardo Fonseca Marquez e Lorena de Paula Santos.

O conteúdo vai da definição de sistema nebuloso aos conjuntos nebulosos, operadores, relações, inferência e controle. Cada página combina uma simulação calculada pelo programa com explicações produzidas por um modelo de linguagem (Gemini ou OpenAI) a partir dos números da própria simulação. A IA explica, mas não calcula.

## Como executar

Requisitos: Python 3.10 ou mais recente.

- **Windows:** dois cliques em `executar.bat`. Na primeira vez ele instala as dependências.
- **macOS e Linux:** `./executar.sh` no terminal.

Manualmente:

```bash
cd tutor_fuzzy
python3 -m venv .venv
source .venv/bin/activate          # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

O navegador abre em `http://localhost:8501`.

### Ativando a IA

Sem chave, tudo funciona no **modo offline** (explicações por regras e tutor com base de respostas revisadas). Para ativar a IA generativa:

1. Gere uma chave gratuita do Gemini em https://aistudio.google.com/apikey (ou use uma chave da OpenAI).
2. Na barra lateral do app, escolha o provedor e cole a chave.

Alternativa: definir a variável de ambiente `GEMINI_API_KEY` (ou `OPENAI_API_KEY`) antes de abrir o app. A chave não deve ser incluída nos arquivos entregues.

## Conteúdo

| Página | Conteúdo |
|---|---|
| 1. Introdução e aplicações | Conhecimento objetivo e subjetivo, controle de nível e do chuveiro, sistema nebuloso como mapeamento não linear, tarefas e áreas de aplicação |
| 2. Conjuntos nebulosos | Função característica e função de pertinência, notação discreta e contínua, funções no padrão do MATLAB (trimf, trapmf, gaussmf, gbellmf, sigmf), suporte, α-corte, convexidade, subconjunto, complementos de Zadeh, Sugeno e Yager, t-normas, s-normas e leis de De Morgan |
| 3. Relações nebulosas | "x é próximo de y", "x é muito maior que y" e composição max-min, max-produto e max-estrela |
| 4. Raciocínio e inferência | Variável linguística e modificadores, modus ponens generalizado, inferência de Mamdani com conjuntos discretos e comparação entre Mamdani, Sugeno e Tsukamoto |
| 5. Sistemas de inferência | Sistemas de Mamdani passo a passo, centro de gravidade e média dos máximos, e a aproximação de y = x² |
| 6. Controle nebuloso | Controle do nível de um tanque com as regras de um operador e e(t) = h(t) − h_ref(t) |

## Recursos de IA pedidos no enunciado

| Pedido | Onde está |
|---|---|
| Chatbot que responde dúvidas | Página **Tutor**. Adapta a linguagem ao nível escolhido e consulta uma base de respostas revisadas, com referências bibliográficas |
| Visualizador interativo de funções de pertinência | Página **2. Conjuntos nebulosos** |
| Simulador de controle fuzzy com explicações em tempo real | Página **6. Controle nebuloso**. A IA explica a decisão do controlador em qualquer instante |
| Gerador automático de exemplos | Página **Gerador de exemplos**. O modelo propõe um sistema completo em JSON, o validador confere e devolve os erros para correção |
| Checkpoints críticos de precisão técnica | Página **Validação**. Teste cruzado com o scikit-fuzzy, conferência com propriedades conhecidas da teoria, erros comuns de respostas de IA e log de todas as interações |
| Feedback loops interativos | Página **Quiz**. Erros geram recomendações de revisão e podem ser enviados ao tutor com um clique |

## Estrutura

```
app.py                 navegação e barra lateral
ui.py                  componentes de interface compartilhados
core/mf.py             funções de pertinência (notação do MATLAB), propriedades, complementos, t-normas e s-normas
core/relacoes.py       relações nebulosas e composição
core/raciocinio.py     modus ponens generalizado, exercício de Mamdani e variável linguística
core/modelos.py        Mamdani, Sugeno e Tsukamoto com duas regras
core/motor.py          motor de inferência de Mamdani, validador e checkpoint com o scikit-fuzzy
core/aproximacao.py    aproximação de y = x²
core/controle.py       tanque, regras do operador e simulação
core/biblioteca.py     sistemas prontos revisados
core/ia.py             integração com Gemini e OpenAI, prompts e registro em logs/interacoes_ia.jsonl
core/explicacoes.py    explicações determinísticas (modo offline)
core/conhecimento.py   base do tutor, banco do quiz, checkpoints e referências
paginas/               uma página por tema
tests/                 testes automáticos
```

## Modo demonstração

Para apresentar sem internet, o programa pode reproduzir respostas reais que o modelo gerou antes e que ficaram registradas no log.

```bash
TUTOR_REPLAY=logs/interacoes_ia.jsonl streamlit run app.py
```

## Testes

```bash
python -m pytest -q
```

Os testes conferem o motor contra o scikit-fuzzy, as funções de pertinência contra as fórmulas, os axiomas de cada operador contra o resultado esperado pela teoria, os exercícios de composição e de Mamdani, a simulação do tanque e a execução de todas as páginas, com e sem IA (modelo simulado).

## Referências

- JANG, J.-S. R.; SUN, C.-T.; MIZUTANI, E. Neuro-Fuzzy and Soft Computing. Upper Saddle River: Prentice Hall, 1997.
- KLIR, G. J.; YUAN, B. Fuzzy Sets and Fuzzy Logic: Theory and Applications. Upper Saddle River: Prentice Hall, 1995.
- MENDEL, J. M. Fuzzy logic systems for engineering: a tutorial. Proceedings of the IEEE, v. 83, n. 3, p. 345-377, 1995.
- PEDRYCZ, W.; GOMIDE, F. Fuzzy Systems Engineering: Toward Human-Centric Computing. Hoboken: Wiley-IEEE Press, 2007.
- ZADEH, L. A. Fuzzy sets. Information and Control, v. 8, p. 338-353, 1965.
