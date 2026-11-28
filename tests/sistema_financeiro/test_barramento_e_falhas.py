"""Barramento e a decisão sobre falhas de reação: ISOLAR e REGISTRAR."""

from datetime import date

import pytest

from financeiro.aplicacao.casos_de_uso import RegistrarLancamento
from financeiro.aplicacao.manipuladores import RegistrarNaAuditoria
from financeiro.composicao import montar_sistema
from financeiro.dominio.conta import Conta
from financeiro.dominio.eventos import (
    ContaAberta,
    EventoDeDominio,
    LancamentoRegistrado,
    SaldoFicouNegativo,
)
from financeiro.infraestrutura.barramento import BarramentoEmMemoria
from financeiro.infraestrutura.memoria import (
    AuditoriaEmMemoria,
    RegistroDeFalhasEmMemoria,
    RepositorioDeContasEmMemoria,
)
from financeiro.infraestrutura.notificadores import NotificadorEmMemoria


class Gravador:
    def __init__(self) -> None:
        self.recebidos: list[EventoDeDominio] = []

    def __call__(self, evento: EventoDeDominio) -> None:
        self.recebidos.append(evento)


class ReacaoQueFalha:
    def __call__(self, evento: EventoDeDominio) -> None:
        raise RuntimeError("serviço de e-mail fora do ar")


@pytest.fixture
def falhas() -> RegistroDeFalhasEmMemoria:
    return RegistroDeFalhasEmMemoria()


@pytest.fixture
def barramento(falhas: RegistroDeFalhasEmMemoria) -> BarramentoEmMemoria:
    return BarramentoEmMemoria(falhas)


class TestEntrega:

    def test_entrega_so_para_quem_assinou_o_tipo(self, barramento) -> None:
        de_conta, de_saldo = Gravador(), Gravador()
        barramento.assinar(ContaAberta, de_conta)
        barramento.assinar(SaldoFicouNegativo, de_saldo)
        evento = ContaAberta("c", "A", 0.0)
        barramento.publicar(evento)
        assert de_conta.recebidos == [evento]
        assert de_saldo.recebidos == []

    def test_assinar_tipo_base_recebe_todos(self, barramento) -> None:
        todos = Gravador()
        barramento.assinar(EventoDeDominio, todos)
        barramento.publicar(ContaAberta("c", "A", 0.0))
        barramento.publicar(SaldoFicouNegativo("c", -1.0))
        assert len(todos.recebidos) == 2

    def test_publicar_sem_assinantes_nao_faz_nada(self, barramento, falhas) -> None:
        barramento.publicar(ContaAberta("c", "A", 0.0))
        assert falhas.listar() == []

    def test_assinatura_invalida(self, barramento) -> None:
        with pytest.raises(TypeError):
            barramento.assinar(str, Gravador())  # type: ignore[arg-type]
        with pytest.raises(TypeError):
            barramento.assinar(ContaAberta, "não chamável")  # type: ignore[arg-type]


class TestFalhaDeReacao:

    def test_falha_e_isolada_e_os_outros_continuam(self, barramento, falhas) -> None:
        antes, depois = Gravador(), Gravador()
        barramento.assinar(ContaAberta, antes)
        barramento.assinar(ContaAberta, ReacaoQueFalha())
        barramento.assinar(ContaAberta, depois)

        barramento.publicar(ContaAberta("c", "A", 0.0))  # não lança

        assert len(antes.recebidos) == 1
        assert len(depois.recebidos) == 1
        (falha,) = falhas.listar()
        assert falha.evento == "ContaAberta"
        assert falha.manipulador == "ReacaoQueFalha"
        assert "serviço de e-mail fora do ar" in falha.erro

    def test_falha_e_logada(self, barramento, caplog) -> None:
        barramento.assinar(ContaAberta, ReacaoQueFalha())
        with caplog.at_level("WARNING"):
            barramento.publicar(ContaAberta("c", "A", 0.0))
        assert "ReacaoQueFalha" in caplog.text

    def test_caso_de_uso_conclui_mesmo_se_uma_reacao_falha(self, barramento, falhas) -> None:
        """O lançamento é um fato gravado; a reação que falhou não o desfaz."""
        repositorio = RepositorioDeContasEmMemoria()
        auditoria = AuditoriaEmMemoria()
        barramento.assinar(LancamentoRegistrado, ReacaoQueFalha())
        barramento.assinar(EventoDeDominio, RegistrarNaAuditoria(auditoria))
        conta = Conta("Nubank")
        repositorio.salvar(conta)

        RegistrarLancamento(repositorio, barramento).executar(
            conta.id, "Salário", 5000, date(2026, 3, 5), "Salário"
        )

        assert repositorio.obter(conta.id).saldo == 5000
        assert [r.evento for r in auditoria.listar()] == ["LancamentoRegistrado"]
        assert [f.manipulador for f in falhas.listar()] == ["ReacaoQueFalha"]

    def test_falha_ao_registrar_a_falha_tambem_nao_derruba(self) -> None:
        class RegistroQuebrado(RegistroDeFalhasEmMemoria):
            def registrar(self, falha):  # type: ignore[override]
                raise OSError("disco cheio")

        barramento = BarramentoEmMemoria(RegistroQuebrado())
        barramento.assinar(ContaAberta, ReacaoQueFalha())
        barramento.publicar(ContaAberta("c", "A", 0.0))


class TestSistemaMontado:

    def test_fluxo_completo_ate_o_ultimo_manipulador(self, tmp_path) -> None:
        notificador = NotificadorEmMemoria()
        with montar_sistema(str(tmp_path / "s.db"), notificador, valor_de_gasto_alto=1000) as sistema:
            casos = sistema.casos_de_uso
            conta = casos.abrir_conta.executar("Nubank", 100, "cheque_especial", 5000)
            casos.registrar_lancamento.executar(conta.id, "Notebook", -4000, date(2026, 3, 5), "Eletrônicos")

            eventos = [r.evento for r in casos.consultar_auditoria.executar()]
            assert eventos == ["ContaAberta", "LancamentoRegistrado", "SaldoFicouNegativo"]
            assert len(notificador.mensagens) == 2
            assert any("Gasto alto" in m for m in notificador.mensagens)
            assert any("saldo negativo" in m for m in notificador.mensagens)
            assert casos.consultar_falhas.executar() == []
