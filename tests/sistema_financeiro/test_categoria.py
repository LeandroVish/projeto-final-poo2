import pytest

from financeiro.dominio.categoria import Categoria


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

    def test_categorias_com_mesmo_nome_sao_iguais(self) -> None:
        assert Categoria("Lazer") == Categoria(" Lazer ")
        assert len({Categoria("Lazer"), Categoria("Lazer")}) == 1
