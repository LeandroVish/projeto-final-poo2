import sqlite3

ESQUEMA = """
CREATE TABLE IF NOT EXISTS contas (
    id                 TEXT PRIMARY KEY,
    nome               TEXT NOT NULL,
    saldo_inicial      REAL NOT NULL,
    estado             TEXT NOT NULL,
    politica_tipo      TEXT NOT NULL,
    politica_parametro REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS lancamentos (
    id         TEXT PRIMARY KEY,
    conta_id   TEXT NOT NULL REFERENCES contas(id),
    descricao  TEXT NOT NULL,
    valor      REAL NOT NULL,
    data       TEXT NOT NULL,
    categoria  TEXT NOT NULL,
    ordem      INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_lancamentos_conta ON lancamentos(conta_id, ordem);

CREATE TABLE IF NOT EXISTS auditoria (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ocorrido_em TEXT NOT NULL,
    evento      TEXT NOT NULL,
    conta_id    TEXT NOT NULL,
    detalhe     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS falhas_de_reacao (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ocorrido_em TEXT NOT NULL,
    evento      TEXT NOT NULL,
    manipulador TEXT NOT NULL,
    erro        TEXT NOT NULL
);
"""


def abrir_conexao(caminho: str) -> sqlite3.Connection:
    """Abre (ou cria) o banco e garante o esquema. `":memory:"` serve para testes."""
    conexao = sqlite3.connect(caminho)
    conexao.execute("PRAGMA foreign_keys = ON")
    conexao.executescript(ESQUEMA)
    conexao.commit()
    return conexao
