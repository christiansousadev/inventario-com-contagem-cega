# Inventário com contagem cega

Uma contagem física com dois operadores e um supervisor. A API dos operadores entrega somente SKU, descrição e rodada disponível. A supervisão pode verificar diferenças e justificar o ajuste de estoque.

## Reproduzir

Instale Docker com Compose, execute `docker compose up -d --build --wait` e abra **http://localhost:8710**. Selecione os postos na interface; para uso simultâneo, abra navegadores com sessões independentes.

| SKU | Operador 1 | Operador 2 | Supervisão |
|---|---:|---:|---|
| CX-01 | 18 | 18 | Ajuste de −2 |
| FT-02 | 12 | Dispensado | Sem ajuste |
| LT-03 | 7 | 6 | Confirme 6 e escreva o motivo |

Após a primeira rodada, o segundo operador recebe duas tarefas. Na supervisão, revise o LT-03 e feche o inventário. Os saldos finais serão 18, 12 e 6 unidades. A trilha terá dois movimentos e o total passará de 37 a 36. Use o modo responsivo do navegador para conferir a tela de contagem a 360 px.

## Contagem e ajustes no navegador

<img src="docs/operador.png" alt="Tela de contagem do operador no celular, sem saldo esperado" width="240">

![Relatório da supervisão com os dois ajustes lançados](docs/fechamento.png)

## Verificar

```powershell
docker compose exec api python -m inventario preparar
docker compose run --rm api python -m pytest -q
docker compose run --rm web npm test -- --run
docker compose down
```

A preparação é idempotente. A suíte de integração cria um esquema temporário no PostgreSQL e verifica ocultação de saldos na API, perfis, zero, quantidade negativa, reenvio da contagem e fechamento concorrente. Os dados sintéticos de referência residem em `dados/exemplo/`.

## Persistência

O saldo de abertura fica congelado por SKU e local. O sistema admite uma sessão aberta por local; o único escritor de movimentos nesta aplicação é o fechamento da supervisão. O servidor bloqueia a sessão, verifica cada quantidade final e grava ajustes e encerramento na mesma transação. Um reenvio retorna o resultado já gravado.

A interface usa React; a API usa FastAPI e PostgreSQL. Os acessos de demonstração e a sessão INV-010 são fictícios. Para repetir o caso desde o início sem alterar os dados anteriores, pare o Compose e suba uma instância com outro nome de projeto (`docker compose -p inventario02 up -d --build --wait`).
