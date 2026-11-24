import pytest

from ecommerce.categoria import Categoria as CategoriaEcommerce


class TestCategoriaEcommerce:

    def test_cria_categoria_com_nome(self) -> None:
        cat = CategoriaEcommerce("Livro")
        assert cat.nome == "Livro"
