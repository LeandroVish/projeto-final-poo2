"""Testes de arquitetura: verificam a regra de dependência lendo os imports do código-fonte."""

import ast
from pathlib import Path

import pytest

import financeiro

RAIZ = Path(financeiro.__file__).parent


def modulos_importados(pasta: str) -> dict[str, set[str]]:
    """Para cada arquivo .py da pasta, o conjunto de módulos que ele importa."""
    resultado: dict[str, set[str]] = {}
    for arquivo in sorted((RAIZ / pasta).rglob("*.py")):
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
        importados: set[str] = set()
        for no in ast.walk(arvore):
            if isinstance(no, ast.Import):
                importados.update(alias.name for alias in no.names)
            elif isinstance(no, ast.ImportFrom) and no.module:
                importados.add(no.module)
        resultado[str(arquivo.relative_to(RAIZ))] = importados
    return resultado


def violacoes(pasta: str, proibidos: tuple[str, ...]) -> list[str]:
    return [
        f"{arquivo} importa {modulo}"
        for arquivo, modulos in modulos_importados(pasta).items()
        for modulo in sorted(modulos)
        if any(modulo == p or modulo.startswith(p + ".") for p in proibidos)
    ]


def test_as_tres_camadas_existem() -> None:
    for pasta in ("dominio", "aplicacao", "infraestrutura", "interface"):
        assert (RAIZ / pasta / "__init__.py").exists(), pasta
    assert (RAIZ / "composicao.py").exists()
    assert (RAIZ.parent / "main.py").exists()


def test_dominio_nao_depende_de_nenhuma_outra_camada() -> None:
    proibidos = (
        "financeiro.aplicacao",
        "financeiro.infraestrutura",
        "financeiro.interface",
        "financeiro.composicao",
    )
    assert violacoes("dominio", proibidos) == []


def test_dominio_nao_usa_bibliotecas_de_io() -> None:
    assert violacoes("dominio", ("sqlite3", "logging", "sys", "os")) == []


def test_aplicacao_nao_depende_de_infraestrutura_nem_interface() -> None:
    proibidos = ("financeiro.infraestrutura", "financeiro.interface", "financeiro.composicao", "sqlite3")
    assert violacoes("aplicacao", proibidos) == []


def test_infraestrutura_nao_depende_de_interface_nem_composicao() -> None:
    assert violacoes("infraestrutura", ("financeiro.interface", "financeiro.composicao")) == []


def test_interface_so_conhece_a_aplicacao() -> None:
    proibidos = ("financeiro.dominio", "financeiro.infraestrutura", "financeiro.composicao", "sqlite3")
    assert violacoes("interface", proibidos) == []


def test_sqlite_so_aparece_na_infraestrutura() -> None:
    for pasta in ("dominio", "aplicacao", "interface"):
        assert violacoes(pasta, ("sqlite3",)) == [], pasta


@pytest.mark.parametrize("pasta", ["dominio", "aplicacao", "infraestrutura", "interface"])
def test_detector_enxerga_imports(pasta: str) -> None:
    """Garante que o teste não passa por engano (pasta vazia ou parser quebrado)."""
    assert any(modulos_importados(pasta).values())


def test_detector_acusa_violacao(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "dominio").mkdir()
    (tmp_path / "dominio" / "ruim.py").write_text("import sqlite3\nfrom financeiro.infraestrutura.memoria import X\n")
    monkeypatch.setattr(f"{__name__}.RAIZ", tmp_path)
    assert violacoes("dominio", ("sqlite3", "financeiro.infraestrutura")) == [
        "dominio/ruim.py importa financeiro.infraestrutura.memoria",
        "dominio/ruim.py importa sqlite3",
    ]
