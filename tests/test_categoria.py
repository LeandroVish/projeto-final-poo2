import pytest

from ecommerce.categoria import Categoria as CategoriaEcommerce
from financeiro.categoria import Categoria


class TestCategoriaEcommerce:

    def test_cria_categoria_com_nome(self) -> None:
        cat = CategoriaEcommerce("Livro")
        assert cat.nome == "Livro"


class TestCategoria:

    def test_cria_categoria_com_nome(self) -> None:
        categoria = Categoria("Alimentação")
        assert categoria.nome == "Alimentação"

    def test_remove_espacos_das_bordas(self) -> None:
        categoria = Categoria("  Transporte  ")
        assert categoria.nome == "Transporte"

    def test_nome_vazio_e_invalido(self) -> None:
        with pytest.raises(ValueError):
            Categoria("")
        with pytest.raises(ValueError):
            Categoria("   ")

    def test_nome_nao_pode_ser_alterado(self) -> None:
        categoria = Categoria("Lazer")
        with pytest.raises(AttributeError):
            categoria.nome = "Outro"  # type: ignore[misc]
