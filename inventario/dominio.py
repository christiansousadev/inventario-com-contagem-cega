import json
import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[1]
SESSAO = "INV-010"


def banco():
    return psycopg.connect(os.environ["DB_DSN"], row_factory=dict_row)


def preparar():
    dados = json.loads(
        (ROOT / "dados/exemplo/inventario.json").read_text(encoding="utf-8")
    )
    with banco() as db:
        db.execute((ROOT / "db/migrations/001.sql").read_text())
        for p in dados["produtos"]:
            db.execute(
                "INSERT INTO estoque VALUES(%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                (dados["local"], p["sku"], p["nome"], p["saldo"]),
            )
        nova = db.execute(
            "INSERT INTO sessoes(id,local) VALUES(%s,%s) ON CONFLICT DO NOTHING RETURNING id",
            (dados["sessao"], dados["local"]),
        ).fetchone()
        if nova:
            db.execute(
                """INSERT INTO itens(sessao,sku,nome,esperado)
                          SELECT %s,sku,nome,saldo FROM estoque WHERE local=%s""",
                (dados["sessao"], dados["local"]),
            )


class Conflito(ValueError):
    pass


def listar(db):
    return db.execute(
        """
        SELECT i.*, c1.quantidade AS primeira,c1.operador AS operador1,
               c2.quantidade AS segunda,c2.operador AS operador2
        FROM itens i LEFT JOIN contagens c1 ON(c1.sessao=i.sessao AND c1.sku=i.sku AND c1.rodada=1)
        LEFT JOIN contagens c2 ON(c2.sessao=i.sessao AND c2.sku=i.sku AND c2.rodada=2)
        WHERE i.sessao=%s ORDER BY i.sku""",
        (SESSAO,),
    ).fetchall()


def final(item):
    if item["revisado"] is not None:
        return item["revisado"]
    if item["primeira"] == item["esperado"] or (
        item["segunda"] is not None and item["segunda"] == item["primeira"]
    ):
        return item["primeira"]
    return None


def tarefa(item, operador):
    if item["primeira"] is None:
        return 1
    if (
        item["primeira"] != item["esperado"]
        and item["segunda"] is None
        and item["operador1"] != operador
    ):
        return 2
    return None


def visao(db, perfil):
    sessao = db.execute(
        "SELECT id,local,encerrada FROM sessoes WHERE id=%s", (SESSAO,)
    ).fetchone()
    itens = listar(db)
    if perfil != "supervisor":
        tarefas = []
        if not sessao["encerrada"]:
            for i in itens:
                rodada = tarefa(i, perfil)
                if rodada:
                    tarefas.append(
                        {"sku": i["sku"], "nome": i["nome"], "rodada": rodada}
                    )
        return {**sessao, "perfil": perfil, "tarefas": tarefas}
    for i in itens:
        i["final"] = final(i)
        i["ajuste"] = None if i["final"] is None else i["final"] - i["esperado"]
    movimentos = db.execute(
        "SELECT sku,variacao,autor FROM movimentos WHERE sessao=%s ORDER BY sku",
        (SESSAO,),
    ).fetchall()
    return {**sessao, "perfil": perfil, "itens": itens, "movimentos": movimentos}


def bloquear(db):
    return db.execute(
        "SELECT * FROM sessoes WHERE id=%s FOR UPDATE", (SESSAO,)
    ).fetchone()


def contar(db, operador, sku, rodada, quantidade):
    sessao = bloquear(db)
    item = next((i for i in listar(db) if i["sku"] == sku), None)
    if not item:
        raise Conflito("SKU desconhecido.")
    original = db.execute(
        "SELECT operador,quantidade FROM contagens WHERE sessao=%s AND sku=%s AND rodada=%s",
        (SESSAO, sku, rodada),
    ).fetchone()
    if original == {"operador": operador, "quantidade": quantidade}:
        return
    if sessao["encerrada"] or tarefa(item, operador) != rodada:
        raise Conflito("Esta rodada está encerrada ou pertence a outro operador.")
    db.execute(
        "INSERT INTO contagens(sessao,sku,rodada,operador,quantidade) VALUES (%s,%s,%s,%s,%s)",
        (SESSAO, sku, rodada, operador, quantidade),
    )


def revisar(db, perfil, sku, quantidade, motivo):
    if bloquear(db)["encerrada"]:
        raise Conflito("Inventário encerrado.")
    item = next((i for i in listar(db) if i["sku"] == sku), None)
    if not item or item["segunda"] is None or item["primeira"] == item["segunda"]:
        raise Conflito("Este item não tem duas contagens divergentes.")
    db.execute(
        "UPDATE itens SET revisado=%s,motivo=%s,revisor=%s WHERE sessao=%s AND sku=%s",
        (quantidade, motivo, perfil, SESSAO, sku),
    )


def fechar(db, perfil):
    s = bloquear(db)
    if s["encerrada"]:
        return
    itens = listar(db)
    if any(final(i) is None for i in itens):
        raise Conflito("Complete as contagens e revisões antes do fechamento.")
    for item in itens:
        ajustado = final(item)
        variacao = ajustado - item["esperado"]
        if variacao:
            db.execute(
                "INSERT INTO movimentos(sessao,sku,variacao,autor) VALUES(%s,%s,%s,%s)",
                (SESSAO, item["sku"], variacao, perfil),
            )
            db.execute(
                "UPDATE estoque SET saldo=saldo+%s WHERE local=%s AND sku=%s",
                (variacao, s["local"], item["sku"]),
            )
    db.execute("UPDATE sessoes SET encerrada=true WHERE id=%s", (SESSAO,))
