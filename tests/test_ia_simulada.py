"""Fluxos com IA usando um LLM simulado (sem rede)."""
import copy
import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from core import ia
from core.biblioteca import SISTEMAS

RAIZ = Path(__file__).resolve().parent.parent


def _app(monkeypatch, respostas, chamadas):
    def falso(cfg, mensagens, sistema=ia.SISTEMA_BASE, json_saida=False, origem=""):
        chamadas.append({"origem": origem, "mensagens": mensagens, "json": json_saida})
        return respostas.pop(0)

    monkeypatch.setattr(ia, "gerar", falso)
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=60)
    at.session_state["provedor"] = "gemini"
    at.session_state["chave"] = "chave-de-teste"
    at.run()
    return at


def test_gerador_ciclo_de_correcao(monkeypatch):
    ruim = copy.deepcopy(SISTEMAS["irrigacao"])
    ruim["regras"][0]["entao"] = "inexistente"
    bom = copy.deepcopy(SISTEMAS["irrigacao"])
    bom["justificativa"] = "teste"
    chamadas = []
    at = _app(monkeypatch, [json.dumps(ruim), "```json\n" + json.dumps(bom) + "\n```"], chamadas)
    at.switch_page("paginas/gerador.py")
    at.run()
    at.text_input(key="ger_pedido").set_value("irrigação de uma horta")
    at.run()
    next(b for b in at.button if b.label == "Gerar sistema").click()
    at.run()
    assert not at.exception, at.exception
    assert len(chamadas) == 2
    assert "inexistente" in chamadas[1]["mensagens"][-1]["content"]
    assert len(at.session_state["ger_resultado"]["tentativas"]) == 2


def test_tutor_com_ia(monkeypatch):
    chamadas = []
    at = _app(monkeypatch, ["Resposta simulada do tutor."], chamadas)
    at.switch_page("paginas/tutor.py")
    at.run()
    at.chat_input[0].set_value("o que é defuzzificação?")
    at.run()
    assert not at.exception, at.exception
    assert "MATERIAL DE REFERÊNCIA" in chamadas[0]["mensagens"][-1]["content"]
    assert "centro de gravidade" in chamadas[0]["mensagens"][-1]["content"]


def test_quiz_questao_gerada(monkeypatch):
    q = {"pergunta": "Qual t-norma?", "alternativas": ["min", "max", "soma", "media"], "correta": 0, "explicacao": "min."}
    chamadas = []
    at = _app(monkeypatch, [json.dumps(q)], chamadas)
    at.switch_page("paginas/quiz.py")
    at.run()
    next(b for b in at.button if b.label == "Gerar questão").click()
    at.run()
    assert not at.exception, at.exception
    assert at.session_state["quiz_banco"][0]["pergunta"] == "Qual t-norma?"


def test_explicacao_com_ia(monkeypatch):
    chamadas = []
    monkeypatch.setattr(ia, "explicar", lambda cfg, tarefa, ctx, origem: chamadas.append(ctx) or "Explicação simulada.")
    at = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=60)
    at.session_state["provedor"] = "gemini"
    at.session_state["chave"] = "x"
    at.run()
    at.switch_page("paginas/inferencia.py")
    at.run()
    next(b for b in at.button if b.label == "Explicar com IA").click()
    at.run()
    assert not at.exception, at.exception
    assert "regras_disparadas" in chamadas[0]
    assert any("Explicação simulada." in m.value for m in at.markdown)
    at.switch_page("paginas/raciocinio.py")
    at.run()
    next(b for b in at.button if b.key == "btn_exercicio_mamdani").click()
    at.run()
    assert not at.exception, at.exception
    assert chamadas[-1]["B_linha"] == [0.5, 0.5]


def test_modo_demonstracao(monkeypatch, tmp_path):
    """O modo demonstração devolve as respostas registradas, por origem e nível."""
    log = tmp_path / "log.jsonl"
    pergunta = "PERGUNTA DO ESTUDANTE: o que é alfa-corte?"
    entradas = [
        {"origem": "inferencia", "modelo": "m", "mensagens": [{"role": "user", "content": "x"}], "resposta": "R1"},
        {"origem": "tutor", "modelo": "m", "nivel": "Iniciante", "mensagens": [{"role": "user", "content": pergunta}], "resposta": "T-ini"},
        {"origem": "tutor", "modelo": "m", "nivel": "Avançado", "mensagens": [{"role": "user", "content": pergunta}], "resposta": "T-av"},
        {"origem": "gerador", "modelo": "m", "mensagens": [{"role": "user", "content": "p"}, {"role": "assistant", "content": "G1"},
                                                          {"role": "user", "content": "corrija"}], "resposta": "G2"},
    ]
    log.write_text("\n".join(json.dumps(e) for e in entradas), encoding="utf-8")
    monkeypatch.setenv("TUTOR_REPLAY", str(log))
    monkeypatch.setenv("TUTOR_REPLAY_ATRASO", "0")
    cfg = {"provedor": "offline", "nivel": "Avançado"}
    assert ia.gerar(cfg, [{"role": "user", "content": "x"}], origem="inferencia") == "R1"
    assert ia.gerar(cfg, [{"role": "user", "content": pergunta}], origem="tutor") == "T-av"
    assert ia.gerar({**cfg, "nivel": "Iniciante"}, [{"role": "user", "content": pergunta}], origem="tutor") == "T-ini"
    assert ia.gerar(cfg, [{"role": "user", "content": "p"}], origem="gerador") == "G1"
    assert ia.gerar(cfg, [{"role": "user", "content": "p"}, {"role": "assistant", "content": "G1"},
                          {"role": "user", "content": "corrija"}], origem="gerador") == "G2"
    # pedidos que não foram gravados caem no modo offline, nunca recebem a resposta de outro pedido
    for msgs, origem in [([{"role": "user", "content": "y"}], "inferencia"),
                         ([{"role": "user", "content": "PERGUNTA DO ESTUDANTE: o que é suporte?"}], "tutor"),
                         ([{"role": "user", "content": "outro pedido"}], "gerador")]:
        with pytest.raises(ia.IAErro):
            ia.gerar(cfg, msgs, origem=origem)
    with pytest.raises(ia.IAErro):
        ia.gerar({**cfg, "nivel": "Intermediário"}, [{"role": "user", "content": pergunta}], origem="tutor")


# ----------------------------------------------------------------------
# Falhas do provedor: repetição, modelos de reserva e mensagens legíveis
# ----------------------------------------------------------------------

class _Erro503(Exception):
    def __str__(self):
        return "503 UNAVAILABLE. This model is currently experiencing high demand."


def _cfg():
    return {"provedor": "gemini", "chave": "x", "modelo": "gemini-3.5-flash", "nivel": "Intermediário"}


def test_repete_quando_sobrecarregado(monkeypatch, tmp_path):
    monkeypatch.setattr(ia, "LOG", tmp_path / "log.jsonl")
    monkeypatch.setattr(ia.time, "sleep", lambda s: None)
    chamadas = []

    def falso(chave, modelo, sistema, mensagens, json_saida):
        chamadas.append(modelo)
        if len(chamadas) < 3:
            raise _Erro503()
        return "ok"

    monkeypatch.setattr(ia, "_gemini", falso)
    assert ia.gerar(_cfg(), [{"role": "user", "content": "oi"}], origem="teste") == "ok"
    assert chamadas == ["gemini-3.5-flash"] * 3
    assert ia.ultimo_modelo == "gemini-3.5-flash"


def test_passa_para_modelo_de_reserva(monkeypatch, tmp_path):
    monkeypatch.setattr(ia, "LOG", tmp_path / "log.jsonl")
    monkeypatch.setattr(ia.time, "sleep", lambda s: None)
    chamadas = []

    def falso(chave, modelo, sistema, mensagens, json_saida):
        chamadas.append(modelo)
        if modelo == "gemini-3.5-flash":
            raise _Erro503()
        return f"resposta de {modelo}"

    monkeypatch.setattr(ia, "_gemini", falso)
    texto = ia.gerar(_cfg(), [{"role": "user", "content": "oi"}], origem="teste")
    assert texto == "resposta de gemini-3.5-flash-lite" and ia.ultimo_modelo == "gemini-3.5-flash-lite"
    registro = ia.ler_log()[-1]
    assert registro["modelo"] == "gemini-3.5-flash-lite" and registro["modelo_pedido"] == "gemini-3.5-flash"


def test_sobrecarga_persistente_vira_mensagem_legivel(monkeypatch, tmp_path):
    monkeypatch.setattr(ia, "LOG", tmp_path / "log.jsonl")
    monkeypatch.setattr(ia.time, "sleep", lambda s: None)

    def falso(*a):
        raise _Erro503()

    monkeypatch.setattr(ia, "_gemini", falso)
    with pytest.raises(ia.IAErro, match="sobrecarregados"):
        ia.gerar(_cfg(), [{"role": "user", "content": "oi"}], origem="teste")
    assert "erro" in ia.ler_log()[-1]


def test_chave_invalida_nao_repete(monkeypatch, tmp_path):
    monkeypatch.setattr(ia, "LOG", tmp_path / "log.jsonl")
    monkeypatch.setattr(ia.time, "sleep", lambda s: None)
    chamadas = []

    def falso(chave, modelo, *a):
        chamadas.append(modelo)
        raise Exception("400 INVALID_ARGUMENT. API key not valid. Please pass a valid API key.")

    monkeypatch.setattr(ia, "_gemini", falso)
    with pytest.raises(ia.IAErro, match="chave de API foi recusada"):
        ia.gerar(_cfg(), [{"role": "user", "content": "oi"}], origem="teste")
    assert chamadas == ["gemini-3.5-flash"]


def test_sugestoes_do_tutor_acham_a_propria_resposta():
    import re
    from pathlib import Path
    from core import conhecimento as kb
    src = (Path(__file__).resolve().parent.parent / "paginas" / "tutor.py").read_text(encoding="utf-8")
    for pergunta in re.findall(r'"(.*\?)",', src):
        assert kb.buscar_faq(pergunta, n=1)[0][1]["pergunta"] == pergunta


def test_virgula_decimal_so_dentro_das_formulas():
    texto = "Resulta em [0,5, 0,1]. Logo $w_1 = 0,5$ e $$B' = [0,3, 0,5]$$, com f(1,2)."
    assert ia.virgula_decimal(texto) == ("Resulta em [0,5, 0,1]. Logo $w_1 = 0{,}5$ e $$B' = [0{,}3, 0{,}5]$$, "
                                         "com f(1,2).")
    assert ia.virgula_decimal("$$\\mu_A: X\\to[0,1]$$ e $x \\in [10, 40]$") == "$$\\mu_A: X\\to[0,1]$$ e $x \\in [10, 40]$"
    assert ia.virgula_decimal("$[0,5, 1]$ e $]0,1[$") == "$[0{,}5, 1]$ e $]0,1[$"


def test_replay_informa_o_modelo_de_cada_resposta(monkeypatch, tmp_path):
    log = tmp_path / "log.jsonl"
    entradas = [
        {"origem": "exercicio_mamdani", "modelo": "gemini-3.5-flash", "mensagens": [{"role": "user", "content": "x"}],
         "resposta": "A"},
        {"origem": "instante_controle", "modelo": "gemini-3.5-flash-lite", "modelo_pedido": "gemini-3.5-flash",
         "mensagens": [{"role": "user", "content": "y"}], "resposta": "B"},
    ]
    log.write_text("\n".join(json.dumps(e) for e in entradas), encoding="utf-8")
    monkeypatch.setenv("TUTOR_REPLAY", str(log))
    monkeypatch.setenv("TUTOR_REPLAY_ATRASO", "0")
    assert ia.modelo_replay() == "gemini-3.5-flash"
    assert ia.gerar({}, [{"role": "user", "content": "x"}], origem="exercicio_mamdani") == "A"
    assert ia.ultimo_modelo == "gemini-3.5-flash"
    assert ia.gerar({}, [{"role": "user", "content": "y"}], origem="instante_controle") == "B"
    assert ia.ultimo_modelo == "gemini-3.5-flash-lite"


def test_resposta_vazia_passa_para_reserva_e_fica_no_log(monkeypatch, tmp_path):
    log = tmp_path / "log.jsonl"
    monkeypatch.setattr(ia, "LOG", log)
    monkeypatch.delenv("TUTOR_REPLAY", raising=False)
    chamados = []

    def falso(chave, modelo, sistema, mensagens, json_saida):
        chamados.append(modelo)
        if modelo == ia.MODELOS_PADRAO["gemini"]:
            raise ia.RespostaVazia("o modelo devolveu uma resposta vazia (STOP)")
        return "{}"

    monkeypatch.setattr(ia, "_gemini", falso)
    cfg = {"provedor": "gemini", "chave": "x", "modelo": ia.MODELOS_PADRAO["gemini"], "nivel": "Intermediário"}
    assert ia.gerar(cfg, [{"role": "user", "content": "p"}], json_saida=True, origem="gerador") == "{}"
    assert chamados == [ia.MODELOS_PADRAO["gemini"], ia.MODELOS_RESERVA["gemini"][0]]
    entrada = json.loads(log.read_text(encoding="utf-8").splitlines()[-1])
    assert entrada["origem"] == "gerador" and entrada["modelo"] == ia.MODELOS_RESERVA["gemini"][0]
