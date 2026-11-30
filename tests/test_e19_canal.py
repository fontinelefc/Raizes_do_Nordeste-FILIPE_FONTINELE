"""E19 — Multicanalidade: canal WEB e filtro do painel por canal (RF09, RF10; roteiro da trilha).

O canal de origem (``canal``; no roteiro, ``canalPedido``) é obrigatório na
criação. O WEB segue as regras do APP: vale sem login e para o cliente logado;
o atendente continua só com o BALCAO. O painel da unidade aceita ``canal`` como
filtro opcional, combinado com ``status``, e o total respeita os dois.

O relógio fica fixo ao meio-dia de Recife (D70), e cada teste roda numa
transação desfeita no fim (D64).
"""

import pytest
from sqlalchemy import text

from tests.apoio import MEIO_DIA_RECIFE, auth, codigo

PEDIDO_WEB = {"unidade_id": 1, "canal": "WEB", "itens": [{"produto_id": 5, "quantidade": 1}]}
PEDIDO_APP = {"unidade_id": 1, "canal": "APP", "itens": [{"produto_id": 5, "quantidade": 1}]}
PAINEL = "/api/v1/unidades/1/pedidos"


@pytest.fixture(autouse=True)
def relogio_fixo(api):
    api.app.state.relogio = lambda: MEIO_DIA_RECIFE


def _criar(api, corpo, token: str | None = None):
    return api.post("/api/v1/pedidos", json=corpo, headers=auth(token) if token else {})


def _contar(sessao, canal: str, status: str | None = None) -> int:
    """Pedidos de Recife no canal (e no status) pedido, contados direto no banco."""
    sql = "SELECT COUNT(*) FROM pedido WHERE unidade_id = 1 AND canal = :canal"
    if status is not None:
        sql += " AND status = :status"
    return sessao.scalar(text(sql), {"canal": canal, "status": status})


# ---- Criação no canal WEB ----

def test_pedido_anonimo_no_canal_web(api):
    resposta = _criar(api, PEDIDO_WEB)
    assert resposta.status_code == 201
    pedido = resposta.json()
    assert pedido["canal"] == "WEB" and pedido["status"] == "AGUARDANDO_PAGAMENTO"
    assert pedido["cliente_id"] is None and pedido["token_pedido"]  # anônimo recebe token_pedido (D46)


def test_cliente_logado_no_canal_web(api, tokens):
    resposta = _criar(api, PEDIDO_WEB, tokens["maria"])
    assert resposta.status_code == 201
    pedido = resposta.json()
    assert pedido["canal"] == "WEB" and pedido["cliente_id"] == 1 and pedido["token_pedido"] is None


def test_atendente_nao_cria_pedido_web(api, tokens):
    resposta = _criar(api, PEDIDO_WEB, tokens["atendente_recife"])
    assert resposta.status_code == 403 and codigo(resposta) == "SEM_PERMISSAO"


def test_canal_obrigatorio_e_dentro_da_enumeracao(api):
    sem_canal = _criar(api, {"unidade_id": 1, "itens": [{"produto_id": 5, "quantidade": 1}]})
    assert sem_canal.status_code == 422 and codigo(sem_canal) == "VALIDACAO"
    invalido = _criar(api, {**PEDIDO_WEB, "canal": "CELULAR"})
    assert invalido.status_code == 422 and codigo(invalido) == "VALIDACAO"


# ---- Painel filtrado por canal ----

def test_painel_filtra_por_canal_e_combina_com_status(api, sessao, tokens):
    web = _criar(api, PEDIDO_WEB).json()
    app = _criar(api, PEDIDO_APP).json()
    gerente = auth(tokens["gerente_recife"])

    resposta = api.get(PAINEL, params={"canal": "WEB", "limit": 100}, headers=gerente)
    assert resposta.status_code == 200
    corpo = resposta.json()
    ids = [p["id"] for p in corpo["itens"]]
    assert web["id"] in ids and app["id"] not in ids
    assert all(p["canal"] == "WEB" for p in corpo["itens"])
    assert corpo["total"] == _contar(sessao, "WEB") >= 1

    combinado = api.get(
        PAINEL, params={"canal": "WEB", "status": "AGUARDANDO_PAGAMENTO", "limit": 100}, headers=gerente
    ).json()
    assert web["id"] in [p["id"] for p in combinado["itens"]]
    assert all(p["canal"] == "WEB" and p["status"] == "AGUARDANDO_PAGAMENTO" for p in combinado["itens"])
    assert combinado["total"] == _contar(sessao, "WEB", "AGUARDANDO_PAGAMENTO")

    vazio = api.get(PAINEL, params={"canal": "WEB", "status": "ENTREGUE"}, headers=gerente)
    assert vazio.json() == {"itens": [], "total": 0}


def test_painel_com_canal_invalido(api, tokens):
    resposta = api.get(PAINEL, params={"canal": "CELULAR"}, headers=auth(tokens["gerente_recife"]))
    assert resposta.status_code == 422 and codigo(resposta) == "VALIDACAO"
