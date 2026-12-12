# Blind inventory count

[![Ler em português (PT-BR)](docs/readme-pt-br.svg)](README.pt-BR.md)

Two operators count physical stock independently. A supervisor resolves one disagreement and posts two inventory adjustments. The operator API exposes only the SKU, description and available round so the opening balance cannot influence the count.

<img src="docs/operador.png" alt="Mobile operator view showing a counting task without the expected stock quantity" width="270">

*Operator view on a narrow screen. The exercise uses fictional warehouse ALM-DEMO and session INV-010.*

## Count the sample inventory

Use PowerShell and Docker Compose from this directory. Run `docker compose up -d --build --wait`, then open [the app](http://localhost:8710). The React interface calls FastAPI, which prepares the [sample inventory](dados/exemplo/inventario.json) in PostgreSQL. Use separate browser profiles for simultaneous sessions.

| SKU | Operator 1 | Operator 2 | Supervisor |
|---|---:|---:|---|
| CX-01 | 18 | 18 | Accept the matching recount, adjustment −2 |
| FT-02 | 12 | No recount | No change |
| LT-03 | 7 | 6 | Confirm 6 with a reason, adjustment +1 |

1. As operator 1, submit all three first counts. The second operator receives just two tasks because FT-02 matches its opening quantity.
2. Switch to operator 2 and record the two recounts. Only LT-03 still needs a decision.
3. As supervisor, enter 6 for LT-03, supply a reason under **Justificativa** and choose **Registrar revisão**. Then select **Fechar inventário**.

![Supervisor report with two adjustments and closing inventory of 36 units](docs/fechamento.png)

Compare against the [expected balances](dados/exemplo/esperado.json). The final quantities are **18, 12 and 6**, respectively. The opening 37 units become 36 after the two adjustments. The browser's responsive mode can reproduce the count screen at 360 pixels wide.

## Verify and stop

```powershell
docker compose exec api python -m inventario preparar
docker compose run --rm api python -m pytest -q
docker compose run --rm web npm test -- --run
docker compose down
```

The preparation command preserves an existing session. [API tests](tests/test_fluxo.py) use temporary PostgreSQL schemas to check role permissions, hidden balances, zero and negative quantities, retries and concurrent closing. [Frontend tests](web/src/model.test.ts) check quantity handling.

## What keeps a count consistent

The [domain logic](inventario/dominio.py) freezes the opening balance by SKU and location. Each location can have one open count. Only the supervisor's closing operation writes stock movements. The server locks the session and commits the adjustments and final state together. Repeating that request returns the existing result.

The access buttons use local demo identities. To replay with a new volume after stopping the stack, run `docker compose -p inventory02 up -d --build --wait` and later `docker compose -p inventory02 down`.

---

[**Developer Christian Sousa**](https://christiansousa.dev)
