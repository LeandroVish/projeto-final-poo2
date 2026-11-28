"""Raiz de composição: o ÚNICO lugar que conhece todas as implementações concretas.

Aqui se decide qual armazenamento usar, qual notificador e quais manipuladores
ouvem quais eventos. Trocar SQLite por outro banco, ou o barramento em memória
por uma fila externa, muda este arquivo e a infraestrutura, não o domínio nem
os casos de uso.
"""

from dataclasses import dataclass

from financeiro.aplicacao.casos_de_uso import (
    AbrirConta,
    BloquearConta,
    CasosDeUso,
    ConsultarAuditoria,
    ConsultarExtrato,
    ConsultarFalhasDeReacao,
    DesbloquearConta,
    EncerrarConta,
    ListarContas,
    RegistrarLancamento,
    TransferirEntreContas,
)
from financeiro.aplicacao.manipuladores import (
    AlertarGastoAlto,
    NotificarSaldoNegativo,
    RegistrarNaAuditoria,
)
from financeiro.aplicacao.portas import Notificador
from financeiro.dominio.eventos import EventoDeDominio, LancamentoRegistrado, SaldoFicouNegativo
from financeiro.infraestrutura.barramento import BarramentoEmMemoria
from financeiro.infraestrutura.fabricas import (
    FabricaDeArmazenamento,
    FabricaEmMemoria,
    FabricaSQLite,
)
from financeiro.infraestrutura.notificadores import NotificadorDeConsole

VALOR_DE_GASTO_ALTO = 1000.0


@dataclass
class Sistema:
    casos_de_uso: CasosDeUso
    _fabrica: FabricaDeArmazenamento

    def fechar(self) -> None:
        self._fabrica.fechar()

    def __enter__(self) -> "Sistema":
        return self

    def __exit__(self, *_: object) -> None:
        self.fechar()


def montar_sistema(
    caminho_banco: str | None = None,
    notificador: Notificador | None = None,
    valor_de_gasto_alto: float = VALOR_DE_GASTO_ALTO,
) -> Sistema:
    """Monta o sistema. `caminho_banco=None` usa memória; caso contrário, SQLite."""
    fabrica: FabricaDeArmazenamento = (
        FabricaSQLite(caminho_banco) if caminho_banco else FabricaEmMemoria()
    )
    contas = fabrica.criar_repositorio_de_contas()
    auditoria = fabrica.criar_auditoria()
    falhas = fabrica.criar_registro_de_falhas()
    notificador = notificador or NotificadorDeConsole()

    barramento = BarramentoEmMemoria(falhas)
    barramento.assinar(EventoDeDominio, RegistrarNaAuditoria(auditoria))
    barramento.assinar(SaldoFicouNegativo, NotificarSaldoNegativo(notificador))
    barramento.assinar(LancamentoRegistrado, AlertarGastoAlto(notificador, valor_de_gasto_alto))

    casos = CasosDeUso(
        abrir_conta=AbrirConta(contas, barramento),
        registrar_lancamento=RegistrarLancamento(contas, barramento),
        transferir=TransferirEntreContas(contas, barramento),
        bloquear_conta=BloquearConta(contas, barramento),
        desbloquear_conta=DesbloquearConta(contas, barramento),
        encerrar_conta=EncerrarConta(contas, barramento),
        listar_contas=ListarContas(contas),
        consultar_extrato=ConsultarExtrato(contas),
        consultar_auditoria=ConsultarAuditoria(auditoria),
        consultar_falhas=ConsultarFalhasDeReacao(falhas),
    )
    return Sistema(casos, fabrica)
