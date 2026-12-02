"""Executa todas as páginas no modo offline e verifica que não há exceções."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parent.parent
PAGINAS = ["inicio", "introducao", "conjuntos", "relacoes", "raciocinio", "inferencia", "controle", "gerador", "tutor",
           "quiz", "validacao"]


def _abrir(pagina):
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=120)
    at.run()
    at.switch_page(f"paginas/{pagina}.py")
    at.run()
    return at


@pytest.mark.parametrize("pagina", PAGINAS)
def test_pagina_sem_erros(pagina):
    at = _abrir(pagina)
    assert not at.exception, at.exception


@pytest.mark.parametrize("pagina", ["introducao", "conjuntos", "relacoes", "raciocinio", "inferencia", "controle"])
def test_botoes_explicar_offline(pagina):
    at = _abrir(pagina)
    n = 0
    for i, b in enumerate(list(at.button)):
        if b.label.startswith("Explicar"):
            at.button[i].click()
            at.run()
            assert not at.exception, (pagina, b.key, at.exception)
            n += 1
    assert n >= 1
    assert any("Modo offline" in c.value for c in at.caption)


def test_operadores_todas_as_opcoes():
    at = _abrir("conjuntos")
    for nome in ["Produto", "Produto limitado", "Produto drástico"]:
        at.radio(key="norma_t").set_value(nome)
        at.run()
        assert not at.exception, nome
    for nome in ["Soma probabilística", "Soma limitada", "Soma drástica"]:
        at.radio(key="norma_s").set_value(nome)
        at.run()
        assert not at.exception, nome
    at.toggle(key="todos_t").set_value(True)
    at.run()
    assert not at.exception


def test_composicao_tipos():
    at = _abrir("relacoes")
    radio = next(r for r in at.radio if r.label == "Composição")
    for tipo in ["max-produto", "max-estrela"]:
        radio.set_value(tipo)
        at.run()
        assert not at.exception, tipo
        radio = next(r for r in at.radio if r.label == "Composição")


def test_controle_so_com_erro():
    at = _abrir("controle")
    next(t for t in at.toggle if t.label.startswith("Considerar")).set_value(False)
    at.run()
    assert not at.exception, at.exception


def test_aplicacao_leva_ao_gerador():
    at = _abrir("introducao")
    next(b for b in at.button if b.key == "area_Robótica").click()
    at.run()
    assert not at.exception, at.exception
    assert "robô" in at.text_input(key="ger_pedido").value


def test_gerador_offline():
    at = _abrir("gerador")
    at.text_input(key="ger_pedido").set_value("aspirador robô para casa")
    at.run()
    next(b for b in at.button if b.label == "Gerar sistema").click()
    at.run()
    assert not at.exception, at.exception
    assert any("Aspirador" in s.value for s in at.subheader)


def test_tutor_offline():
    at = _abrir("tutor")
    at.chat_input[0].set_value("qual a diferença entre mamdani e sugeno?")
    at.run()
    assert not at.exception, at.exception
    assert any("Sugeno" in m.markdown[0].value for m in at.chat_message if m.markdown)


def test_quiz_responder():
    at = _abrir("quiz")
    at.radio[0].set_value(0)
    at.run()
    next(b for b in at.button if b.label == "Responder").click()
    at.run()
    assert not at.exception, at.exception
    assert at.session_state["quiz_feitas"] == 1
