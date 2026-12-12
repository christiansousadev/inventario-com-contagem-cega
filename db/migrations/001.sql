CREATE TABLE IF NOT EXISTS estoque (
    local text NOT NULL, sku text NOT NULL, nome text NOT NULL, saldo integer NOT NULL CHECK(saldo>=0),
    PRIMARY KEY(local,sku)
);
CREATE TABLE IF NOT EXISTS sessoes (
    id text PRIMARY KEY, local text NOT NULL, encerrada boolean DEFAULT false NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS uma_aberta ON sessoes(local) WHERE NOT encerrada;
CREATE TABLE IF NOT EXISTS itens (
    sessao text REFERENCES sessoes, sku text NOT NULL, nome text NOT NULL, esperado integer NOT NULL,
    revisado integer CHECK(revisado>=0), motivo text, revisor text, PRIMARY KEY(sessao,sku)
);
CREATE TABLE IF NOT EXISTS contagens (
    sessao text, sku text, rodada integer CHECK(rodada IN(1,2)), operador text NOT NULL,
    quantidade integer NOT NULL CHECK(quantidade>=0), instante timestamptz DEFAULT now(),
    PRIMARY KEY(sessao,sku,rodada), FOREIGN KEY(sessao,sku) REFERENCES itens
);
CREATE TABLE IF NOT EXISTS movimentos (
    sessao text, sku text, variacao integer NOT NULL, autor text NOT NULL,
    instante timestamptz DEFAULT now(), PRIMARY KEY(sessao,sku), FOREIGN KEY(sessao,sku) REFERENCES itens
);
CREATE TABLE IF NOT EXISTS acessos (
    token text PRIMARY KEY, perfil text NOT NULL, expira timestamptz NOT NULL DEFAULT now()+interval '8 hours'
);
