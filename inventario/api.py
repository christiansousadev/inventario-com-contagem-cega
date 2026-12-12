from hashlib import sha256
from secrets import token_urlsafe
from typing import Literal

from fastapi import Cookie, Depends, FastAPI, HTTPException, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .dominio import Conflito, banco, contar, fechar, revisar, visao

app = FastAPI(title="Inventário cego")
Perfil = Literal["operador-1", "operador-2", "supervisor"]


def conexao():
    with banco() as con:
        yield con


def identidade(inv_sessao: str = Cookie(default=""), db=Depends(conexao)):
    token = sha256(inv_sessao.encode()).hexdigest()
    sessao = db.execute(
        "SELECT perfil FROM acessos WHERE token=%s AND expira>now()", (token,)
    ).fetchone()
    if not sessao:
        raise HTTPException(401, "Escolha um acesso de demonstração.")
    return sessao["perfil"]


def supervisor(perfil=Depends(identidade)):
    if perfil != "supervisor":
        raise HTTPException(403, "Ação exclusiva da supervisão.")
    return perfil


class Acesso(BaseModel):
    perfil: Perfil
    pin: str


class Contagem(BaseModel):
    sku: str
    rodada: Literal[1, 2]
    quantidade: int = Field(ge=0, le=999999, strict=True)


class Revisao(BaseModel):
    sku: str
    quantidade: int = Field(ge=0, le=999999, strict=True)
    motivo: str = Field(min_length=4, max_length=500)


@app.exception_handler(Conflito)
def conflito(request, exc):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.get("/api/saude")
def saude():
    return {"ok": True}


@app.post("/api/acesso")
def acesso(dados: Acesso, resposta: Response, db=Depends(conexao)):
    if dados.pin != "demo-" + dados.perfil:
        raise HTTPException(401, "Código de demonstração inválido.")
    chave = token_urlsafe(32)
    db.execute(
        "INSERT INTO acessos(token,perfil) VALUES(%s,%s)",
        (sha256(chave.encode()).hexdigest(), dados.perfil),
    )
    resposta.set_cookie(
        "inv_sessao", chave, httponly=True, samesite="strict", max_age=28800
    )
    return visao(db, dados.perfil)


@app.get("/api/sessao")
def painel(perfil=Depends(identidade), db=Depends(conexao)):
    return visao(db, perfil)


@app.post("/api/contagens")
def adicionar(dados: Contagem, perfil=Depends(identidade), db=Depends(conexao)):
    if perfil == "supervisor":
        raise HTTPException(403, "Escolha um acesso de operador para contar.")
    contar(db, perfil, dados.sku, dados.rodada, dados.quantidade)
    return visao(db, perfil)


@app.post("/api/revisoes")
def revisar_item(dados: Revisao, perfil=Depends(supervisor), db=Depends(conexao)):
    if len(dados.motivo.strip()) < 4:
        raise HTTPException(422, "Descreva a justificativa.")
    revisar(db, perfil, dados.sku, dados.quantidade, dados.motivo.strip())
    return visao(db, perfil)


@app.post("/api/fechamento")
def fechamento(perfil=Depends(supervisor), db=Depends(conexao)):
    fechar(db, perfil)
    return visao(db, perfil)
