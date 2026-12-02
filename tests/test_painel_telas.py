"""
As três visões do Painel (Coordenação, Gestão de Distrito, Equipe de Saúde) abrem sem erro.

Bug corrigido: na tela "Equipe de Saúde", um distrito sem nenhuma equipe no quadrimestre escolhido deixava a lista
de equipes vazia, o seletor devolvia None e a tela quebrava com KeyError. Acontece, por exemplo, num quadrimestre em
andamento depois de uma importação parcial: só os distritos que receberam fichas aparecem nele.

Os testes usam a cópia estática dos dados (app/dados), sem banco: rodam em qualquer máquina.
Rodar na raiz do projeto:  pytest
"""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parents[1]
PAINEL = str(RAIZ / "app" / "paginas" / "painel.py")
PERFIS = ["Coordenação", "Gestão de Distrito", "Equipe de Saúde"]
TEMPO = 120


@pytest.fixture(autouse=True)
def sem_banco(monkeypatch):
    """Garante a cópia estática: o teste não depende do Neon nem de banco local."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("PAINEL_RAIZ", str(RAIZ))   # o app de teste abaixo roda isolado e acha a raiz por aqui


def abrir(perfil, quadrimestre=None, app=None):
    # "is None", não "or": um AppTest que ainda não rodou não tem elementos e conta como falso
    at = app if app is not None else AppTest.from_file(PAINEL, default_timeout=TEMPO)
    at.run()
    at.sidebar.radio[0].set_value(perfil).run()
    if quadrimestre:
        at.sidebar.select_slider[0].set_value(quadrimestre).run()
        assert at.sidebar.select_slider[0].value == quadrimestre, "o quadrimestre pedido não foi aplicado"
    return at


def escolher_distrito(at, ds):
    seletor = next(s for s in at.selectbox if s.label in ("Distrito", "Meu distrito"))
    seletor.set_value(ds).run()
    return at


def erros(at):
    return [e.value for e in at.exception]


def test_coordenacao_em_todos_os_quadrimestres():
    at = abrir("Coordenação")
    quadrimestres = at.sidebar.select_slider[0].options
    for q in quadrimestres:
        at.sidebar.select_slider[0].set_value(q).run()
        assert erros(at) == [], f"Coordenação quebrou em {q}"


@pytest.mark.parametrize("perfil", ["Gestão de Distrito", "Equipe de Saúde"])
def test_distrito_e_equipe_em_todos_os_distritos(perfil):
    at = abrir(perfil)
    for ds in range(1, 9):
        escolher_distrito(at, ds)
        assert erros(at) == [], f"{perfil} quebrou no DS {ds}"


def _painel_com_quadrimestre_parcial():
    """Painel com um quadrimestre a mais (2026.3) em que só UMA equipe, do DS 8, tem fichas."""
    import os
    import runpy
    import sys
    from pathlib import Path

    import pandas as pd

    raiz = Path(os.environ["PAINEL_RAIZ"])
    sys.path.insert(0, str(raiz / "app"))
    import dados_painel

    original = dados_painel.carregar

    def carregar_parcial():
        tabelas, origem = original()
        resumo = tabelas["resumo_equipes"]
        linha = resumo[(resumo["quadrimestre"] == "2026.2") & (resumo["distrito_sanitario"] == 8)].iloc[[0]].copy()
        linha["quadrimestre"] = "2026.3"
        return {**tabelas, "resumo_equipes": pd.concat([resumo, linha], ignore_index=True)}, origem

    dados_painel.carregar = carregar_parcial
    try:
        runpy.run_path(str(raiz / "app" / "paginas" / "painel.py"), run_name="__main__")
    finally:
        dados_painel.carregar = original


@pytest.mark.parametrize("perfil", PERFIS)
def test_quadrimestre_parcial_com_distrito_sem_equipes(perfil):
    app = AppTest.from_function(_painel_com_quadrimestre_parcial, default_timeout=TEMPO)
    at = abrir(perfil, "2026.3", app=app)
    assert erros(at) == []
    if perfil != "Coordenação":
        escolher_distrito(at, 1)                       # DS 1 não tem nenhuma equipe em 2026.3
        assert erros(at) == [], f"{perfil} quebrou com o DS 1 vazio"
        assert any("Nenhuma equipe" in i.value for i in at.info)
        escolher_distrito(at, 8)                       # DS 8 tem uma: a tela continua funcionando
        assert erros(at) == []
