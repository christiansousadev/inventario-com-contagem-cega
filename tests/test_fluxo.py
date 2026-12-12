import json
import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from urllib.parse import quote, urlencode

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql

from inventario.api import app
from inventario.dominio import ROOT, banco, preparar


@pytest.fixture
def perfis(monkeypatch):
    original = os.environ["DB_DSN"]
    nome = "teste_" + uuid4().hex
    ident = sql.Identifier(nome)
    with psycopg.connect(original, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(ident))
        try:
            monkeypatch.setenv(
                "DB_DSN",
                original
                + "?"
                + urlencode({"options": "-c search_path=" + nome}, quote_via=quote),
            )
            preparar()
            perfis = {}
            for p in ("operador-1", "operador-2", "supervisor"):
                c = TestClient(app)
                assert (
                    c.post(
                        "/api/acesso", json={"perfil": p, "pin": "demo-" + p}
                    ).status_code
                    == 200
                )
                perfis[p] = c
            yield tuple(perfis.values())
        finally:
            admin.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(ident))


def contar(c, sku, rodada, qtd):
    return c.post(
        "/api/contagens", json={"sku": sku, "rodada": rodada, "quantidade": qtd}
    )


def test_contagem_e_fechamento(perfis):
    a, b, s = perfis
    inicial = a.get("/api/sessao").json()
    assert len(inicial["tarefas"]) == 3
    assert all(set(i) == {"sku", "nome", "rodada"} for i in inicial["tarefas"])
    assert s.post("/api/fechamento").status_code == 409
    for sku, q in [("CX-01", 18), ("FT-02", 12), ("LT-03", 7)]:
        assert contar(a, sku, 1, q).status_code == 200
    assert contar(a, "CX-01", 1, 18).status_code == 200
    assert contar(a, "CX-01", 2, 18).status_code == 409
    assert len(b.get("/api/sessao").json()["tarefas"]) == 2
    assert contar(b, "CX-01", 2, 18).status_code == 200
    assert contar(b, "LT-03", 2, 6).status_code == 200
    assert a.post("/api/fechamento").status_code == 403
    assert s.post("/api/fechamento").status_code == 409
    assert (
        s.post(
            "/api/revisoes",
            json={
                "sku": "LT-03",
                "quantidade": 6,
                "motivo": "Recontagem física conferida.",
            },
        ).status_code
        == 200
    )
    with ThreadPoolExecutor(2) as equipe:
        resultados = list(equipe.map(lambda _: s.post("/api/fechamento"), range(2)))
    assert all(r.status_code == 200 for r in resultados)
    esperado = json.loads((ROOT / "dados/exemplo/esperado.json").read_text())
    movimentos = resultados[0].json()["movimentos"]
    assert {m["sku"]: m["variacao"] for m in movimentos} == esperado["movimentos"]
    with banco() as db:
        assert {
            r["sku"]: r["saldo"] for r in db.execute("SELECT sku,saldo FROM estoque")
        } == esperado["saldos"]


def test_quantidades(perfis):
    a, _, _ = perfis
    assert contar(a, "CX-01", 1, -1).status_code == 422
    assert contar(a, "CX-01", 1, 0).status_code == 200
