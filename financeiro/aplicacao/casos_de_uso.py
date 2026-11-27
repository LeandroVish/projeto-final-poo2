"""Casos de uso: cada um é uma operação que o usuário pede ao sistema.

Roteiro comum de um caso de uso que altera dados:
    1. carregar o agregado pelo repositório;
    2. pedir ao domínio que faça a operação (as regras ficam lá);
    3. salvar (atômico);
    4. só depois de salvo, publicar os eventos que o domínio anunciou.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from financeiro.aplicacao.dtos import ContaDTO, ExtratoDTO, LancamentoDTO
from financeiro.aplicacao.erros import ContaNaoEncontrada
from financeiro.aplicacao.portas import (
    BarramentoDeEventos,
    FalhaDeReacao,
    RegistroDeAuditoria,
    RegistroDeFalhas,
    RepositorioDeAuditoria,
)
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conciliacao import Conciliacao
from financeiro.dominio.conta import Conta
from financeiro.dominio.erros import ErroDeDominio
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.politicas_de_limite import FabricaDePoliticaDeLimite
from financeiro.dominio.repositorios import RepositorioDeContas


class _CasoDeUsoComConta:

    def __init__(
        self,
        repositorio: RepositorioDeContas,
        barramento: BarramentoDeEventos,
    ) -> None:
        self._repositorio = repositorio
        self._barramento = barramento

    def _carregar(self, conta_id: str) -> Conta:
        conta = self._repositorio.obter(conta_id)
        if conta is None:
            raise ContaNaoEncontrada(conta_id)
        return conta

    def _salvar_e_publicar(self, contas: Sequence[Conta]) -> None:
        eventos = [evento for conta in contas for evento in conta.recolher_eventos()]
        if len(contas) == 1:
            self._repositorio.salvar(contas[0])
        else:
            self._repositorio.salvar_varias(contas)
        for evento in eventos:
            self._barramento.publicar(evento)


class AbrirConta(_CasoDeUsoComConta):

    def executar(
        self,
        nome: str,
        saldo_inicial: float = 0.0,
        tipo_limite: str = "sem_cheque_especial",
        valor_limite: float = 0.0,
    ) -> ContaDTO:
        politica = FabricaDePoliticaDeLimite.criar(tipo_limite, valor_limite)
        conta = Conta.abrir(nome, saldo_inicial, politica)
        self._salvar_e_publicar([conta])
        return ContaDTO.de(conta)


class RegistrarLancamento(_CasoDeUsoComConta):

    def executar(
        self,
        conta_id: str,
        descricao: str,
        valor: float,
        data: date,
        categoria: str,
    ) -> LancamentoDTO:
        conta = self._carregar(conta_id)
        lancamento = Lancamento(descricao, valor, data, Categoria(categoria))
        conta.registrar(lancamento)
        self._salvar_e_publicar([conta])
        return LancamentoDTO.de(lancamento)


class TransferirEntreContas(_CasoDeUsoComConta):
    """Débito na origem e crédito no destino: ou acontecem os dois, ou nenhum."""

    def executar(
        self,
        origem_id: str,
        destino_id: str,
        valor: float,
        data: date,
        descricao: str = "Transferência",
    ) -> None:
        if origem_id == destino_id:
            raise ErroDeDominio("origem e destino devem ser contas diferentes")
        if isinstance(valor, bool) or not isinstance(valor, (int, float)) or valor <= 0:
            raise ErroDeDominio("valor da transferência deve ser positivo")
        origem = self._carregar(origem_id)
        destino = self._carregar(destino_id)
        categoria = Categoria("Transferência")
        saida = Lancamento(f"{descricao} para {destino.nome}", -valor, data, categoria)
        entrada = Lancamento(f"{descricao} de {origem.nome}", valor, data, categoria)
        Conciliacao(debitos=[saida], creditos=[entrada]).validar()
        origem.registrar(saida)
        destino.registrar(entrada)
        self._salvar_e_publicar([origem, destino])


class BloquearConta(_CasoDeUsoComConta):

    def executar(self, conta_id: str, motivo: str) -> ContaDTO:
        conta = self._carregar(conta_id)
        conta.bloquear(motivo)
        self._salvar_e_publicar([conta])
        return ContaDTO.de(conta)


class DesbloquearConta(_CasoDeUsoComConta):

    def executar(self, conta_id: str) -> ContaDTO:
        conta = self._carregar(conta_id)
        conta.desbloquear()
        self._salvar_e_publicar([conta])
        return ContaDTO.de(conta)


class EncerrarConta(_CasoDeUsoComConta):

    def executar(self, conta_id: str) -> ContaDTO:
        conta = self._carregar(conta_id)
        conta.encerrar()
        self._salvar_e_publicar([conta])
        return ContaDTO.de(conta)


class ListarContas:

    def __init__(self, repositorio: RepositorioDeContas) -> None:
        self._repositorio = repositorio

    def executar(self) -> list[ContaDTO]:
        return [ContaDTO.de(conta) for conta in self._repositorio.listar()]


class ConsultarExtrato:

    def __init__(self, repositorio: RepositorioDeContas) -> None:
        self._repositorio = repositorio

    def executar(self, conta_id: str, mes: int, ano: int) -> ExtratoDTO:
        conta = self._repositorio.obter(conta_id)
        if conta is None:
            raise ContaNaoEncontrada(conta_id)
        return ExtratoDTO.de(conta, conta.extrato(mes, ano))


class ConsultarAuditoria:

    def __init__(self, auditoria: RepositorioDeAuditoria) -> None:
        self._auditoria = auditoria

    def executar(self) -> list[RegistroDeAuditoria]:
        return self._auditoria.listar()


class ConsultarFalhasDeReacao:

    def __init__(self, falhas: RegistroDeFalhas) -> None:
        self._falhas = falhas

    def executar(self) -> list[FalhaDeReacao]:
        return self._falhas.listar()


@dataclass(frozen=True)
class CasosDeUso:
    """Tudo que uma interface pode pedir ao sistema. Montado pela raiz de composição."""

    abrir_conta: AbrirConta
    registrar_lancamento: RegistrarLancamento
    transferir: TransferirEntreContas
    bloquear_conta: BloquearConta
    desbloquear_conta: DesbloquearConta
    encerrar_conta: EncerrarConta
    listar_contas: ListarContas
    consultar_extrato: ConsultarExtrato
    consultar_auditoria: ConsultarAuditoria
    consultar_falhas: ConsultarFalhasDeReacao
