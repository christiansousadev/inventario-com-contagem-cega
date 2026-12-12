import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { perfis, lerQuantidade, type Visao } from "./model";
import "./style.css";

function App() {
  const [dados, setDados] = useState<Visao>(),
    [busy, setBusy] = useState(false),
    [erro, setErro] = useState("");
  const [qtd, setQtd] = useState<Record<string, string>>({}),
    [motivo, setMotivo] = useState<Record<string, string>>({});
  useEffect(() => {
    fetch("/api/sessao")
      .then(async r => {
        if (r.ok) setDados(await r.json());
      })
      .catch(() => setErro("Falha ao consultar a sessão."));
  }, []);
  async function enviar(rota: string, body: Record<string, unknown>) {
    setErro("");
    setBusy(true);
    try {
      const r = await fetch("/api/" + rota, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body)
      });
      const d = await r.json();
      if (!r.ok)
        throw Error(
          typeof d.detail === "string"
            ? d.detail
            : "Revise a quantidade e a justificativa."
        );
      setDados(d);
      setQtd({});
      setMotivo({});
    } catch (e) {
      setErro((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  function quantidade(sku: string) {
    return (
      <label>
        Unidades
        <input
          inputMode="numeric"
          placeholder="0"
          value={qtd[sku] ?? ""}
          onChange={e => setQtd({ ...qtd, [sku]: e.target.value })}
        />
      </label>
    );
  }
  return (
    <main>
      <header>
        <h1>Inventário físico</h1>
        <p>Almoxarifado ALM-DEMO · sessão INV-010</p>
      </header>
      <section>
        <h2>Posto de trabalho</h2>
        <div className="actions">
          {perfis.map((p, i) => (
            <button
              className={dados?.perfil === p ? "" : "secondary"}
              disabled={busy || dados?.perfil === p}
              key={p}
              onClick={() => enviar("acesso", { perfil: p, pin: "demo-" + p })}
            >
              {i < 2 ? "Operador " + (i + 1) : "Supervisão"}
            </button>
          ))}
        </div>
      </section>
      {erro && (
        <p role="alert" className="error">
          {erro}
        </p>
      )}
      {dados?.tarefas && (
        <section>
          <h2>
            {dados.encerrada ? "Inventário encerrado" : "Contagens disponíveis"}
          </h2>
          {!dados.tarefas.length && (
            <p>Nenhuma contagem atribuída a este posto.</p>
          )}
          {dados.tarefas.map(t => (
            <article key={t.sku} className="work">
              <div>
                <h3>
                  {t.sku} · {t.nome}
                </h3>
                <p>{t.rodada === 1 ? "Contagem inicial" : "Recontagem"}</p>
              </div>
              {quantidade(t.sku)}
              <button
                disabled={busy || lerQuantidade(qtd[t.sku] ?? "") === null}
                onClick={() =>
                  enviar("contagens", {
                    sku: t.sku,
                    rodada: t.rodada,
                    quantidade: lerQuantidade(qtd[t.sku])
                  })
                }
              >
                Registrar
              </button>
            </article>
          ))}
        </section>
      )}
      {dados?.itens && (
        <>
          <section>
            <h2>
              {dados.encerrada
                ? "Relatório final"
                : "Conferência da supervisão"}
            </h2>
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    {["SKU", "Abertura", "1ª", "2ª", "Final", "Ajuste"].map(
                      t => (
                        <th key={t}>{t}</th>
                      )
                    )}
                  </tr>
                </thead>
                <tbody>
                  {dados.itens.map(i => (
                    <tr key={i.sku}>
                      <th>{i.sku}</th>
                      {[
                        i.esperado,
                        i.primeira,
                        i.segunda,
                        i.final,
                        i.ajuste
                      ].map((n, k) => (
                        <td key={k}>{n ?? "—"}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {dados.itens
              .filter(i => i.motivo)
              .map(i => (
                <p key={i.sku}>
                  {i.sku} · {i.motivo} ({i.revisor})
                </p>
              ))}
          </section>
          {!dados.encerrada &&
            dados.itens
              .filter(i => i.segunda !== null && i.primeira !== i.segunda)
              .map(i => (
                <section key={i.sku}>
                  <h2>Revisar {i.sku}</h2>
                  {quantidade(i.sku)}
                  <label>
                    Justificativa
                    <textarea
                      value={motivo[i.sku] ?? ""}
                      onChange={e =>
                        setMotivo({ ...motivo, [i.sku]: e.target.value })
                      }
                    />
                  </label>
                  <button
                    disabled={
                      busy ||
                      lerQuantidade(qtd[i.sku] ?? "") === null ||
                      (motivo[i.sku] ?? "").trim().length < 4
                    }
                    onClick={() =>
                      enviar("revisoes", {
                        sku: i.sku,
                        quantidade: lerQuantidade(qtd[i.sku]),
                        motivo: motivo[i.sku]
                      })
                    }
                  >
                    Registrar revisão
                  </button>
                </section>
              ))}
          {!dados.encerrada ? (
            <button
              disabled={busy || dados.itens.some(i => i.final === null)}
              onClick={() => enviar("fechamento", {})}
            >
              Fechar inventário
            </button>
          ) : (
            <section>
              <h2>Movimentos lançados</h2>
              <ul>
                {dados.movimentos?.map(m => (
                  <li key={m.sku}>
                    {m.sku} · {m.variacao > 0 ? "+" : ""}
                    {m.variacao} unidades · {m.autor}
                  </li>
                ))}
              </ul>
            </section>
          )}
        </>
      )}
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
