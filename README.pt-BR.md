# Inventário com contagem cega

[![Read in English](docs/readme-en.svg)](README.md)

Dois operadores contam o estoque físico de forma independente. A supervisão resolve uma divergência e registra dois ajustes. A API dos operadores expõe somente o SKU, a descrição e a rodada disponível para evitar que o saldo de abertura influencie a contagem.

<img src="docs/operador.png" alt="Tela móvel do operador com a tarefa de contagem sem a quantidade esperada" width="270">

*Visão do operador em tela estreita. A demonstração usa o depósito fictício ALM-DEMO e a sessão INV-010.*

## Contar o estoque de exemplo

Use o PowerShell e o Docker Compose nesta pasta. Execute `docker compose up -d --build --wait` e abra a [aplicação](http://localhost:8710). A interface React consulta a API FastAPI, que prepara o [inventário de exemplo](dados/exemplo/inventario.json) no PostgreSQL. Use perfis de navegador separados para sessões simultâneas.

| SKU | Operador 1 | Operador 2 | Supervisão |
|---|---:|---:|---|
| CX-01 | 18 | 18 | Recontagem coincidente, ajuste de −2 |
| FT-02 | 12 | Sem recontagem | Sem ajuste |
| LT-03 | 7 | 6 | Confirme 6 com justificativa, ajuste de +1 |

1. Como operador 1, registre as três contagens iniciais. O operador 2 recebe apenas duas tarefas porque FT-02 coincide com o saldo de abertura.
2. Troque para o operador 2 e registre as duas recontagens. Somente LT-03 ainda precisa de decisão.
3. Na supervisão, informe 6 para LT-03, preencha **Justificativa** e clique em **Registrar revisão**. Depois selecione **Fechar inventário**.

![Relatório da supervisão com dois ajustes e estoque final de 36 unidades](docs/fechamento.png)

Compare o resultado com os [saldos esperados](dados/exemplo/esperado.json). As quantidades finais são **18, 12 e 6**, respectivamente. Os ajustes reduzem o total inicial de 37 para 36 unidades. O modo responsivo do navegador permite reproduzir a tela de contagem com 360 pixels de largura.

## Verificar e encerrar

```powershell
docker compose exec api python -m inventario preparar
docker compose run --rm api python -m pytest -q
docker compose run --rm web npm test -- --run
docker compose down
```

O comando de preparação preserva a sessão existente. Os [testes da API](tests/test_fluxo.py) usam esquemas PostgreSQL temporários para verificar perfis, ocultação de saldos, quantidades zero e negativas, reenvios e fechamentos concorrentes. Os [testes da interface](web/src/model.test.ts) verificam o tratamento de quantidades.

## Como a contagem mantém a consistência

As [regras de domínio](inventario/dominio.py) congelam o saldo de abertura por SKU e local. Cada local admite uma sessão de contagem aberta. Somente o fechamento pela supervisão grava movimentos. O servidor trava a sessão e confirma os ajustes e o encerramento na mesma transação. Repetir a solicitação devolve o resultado existente.

Os botões de acesso usam identidades de demonstração locais. Para repetir o caso com outro volume após parar a instância anterior, use `docker compose -p inventory02 up -d --build --wait` e depois `docker compose -p inventory02 down`.

---

[**Desenvolvedor Christian Sousa**](https://christiansousa.dev)
