"""Menu de terminal. Entrada e saída são injetadas para que o menu possa ser testado."""

from collections.abc import Callable
from datetime import date, datetime

from financeiro.aplicacao.casos_de_uso import CasosDeUso
from financeiro.aplicacao.dtos import ContaDTO
from financeiro.aplicacao.erros import ErroDeNegocio
from financeiro.interface.formatacao import linha_conta, moeda, texto_extrato

OPCOES = """
==== Controle Financeiro ====
 1. Abrir conta
 2. Listar contas
 3. Registrar lançamento
 4. Transferir entre contas
 5. Ver extrato do mês
 6. Bloquear conta
 7. Desbloquear conta
 8. Encerrar conta
 9. Ver auditoria (eventos)
10. Ver falhas de reações
 0. Sair"""

TIPOS_DE_LIMITE = {
    "1": ("sem_cheque_especial", False),
    "2": ("cheque_especial", True),
    "3": ("teto_por_lancamento", True),
}


class EntradaInvalida(Exception):
    """Erro de digitação: problema do meio (terminal), não do negócio."""


class MenuTerminal:

    def __init__(
        self,
        casos: CasosDeUso,
        entrada: Callable[[str], str] = input,
        saida: Callable[[str], None] = print,
    ) -> None:
        self._casos = casos
        self._entrada = entrada
        self._saida = saida
        self._acoes: dict[str, Callable[[], None]] = {
            "1": self._abrir_conta,
            "2": self._listar_contas,
            "3": self._registrar_lancamento,
            "4": self._transferir,
            "5": self._extrato,
            "6": self._bloquear,
            "7": self._desbloquear,
            "8": self._encerrar,
            "9": self._auditoria,
            "10": self._falhas,
        }

    def executar(self) -> None:
        while True:
            self._saida(OPCOES)
            try:
                opcao = self._entrada("Opção: ").strip()
            except EOFError:
                return
            if opcao == "0":
                self._saida("Até logo!")
                return
            acao = self._acoes.get(opcao)
            if acao is None:
                self._saida("Opção inválida.")
                continue
            self._executar_traduzindo_erros(acao)

    def _executar_traduzindo_erros(self, acao: Callable[[], None]) -> None:
        """Erros do negócio e de digitação viram mensagem; o programa não cai."""
        try:
            acao()
        except EntradaInvalida as erro:
            self._saida(f"Entrada inválida: {erro}")
        except ErroDeNegocio as erro:
            self._saida(f"Não foi possível concluir: {erro}")

    # ---------- leitura de dados digitados ----------

    def _perguntar(self, texto: str) -> str:
        return self._entrada(f"{texto}: ").strip()

    def _numero(self, texto: str) -> float:
        bruto = self._perguntar(texto)
        normalizado = bruto.replace(".", "").replace(",", ".") if "," in bruto else bruto
        try:
            return float(normalizado)
        except ValueError:
            raise EntradaInvalida(f"'{bruto}' não é um número") from None

    def _data(self, texto: str) -> date:
        bruto = self._perguntar(f"{texto} (dd/mm/aaaa, vazio = hoje)")
        if not bruto:
            return date.today()
        try:
            return datetime.strptime(bruto, "%d/%m/%Y").date()
        except ValueError:
            raise EntradaInvalida(f"'{bruto}' não é uma data dd/mm/aaaa") from None

    def _inteiro(self, texto: str) -> int:
        bruto = self._perguntar(texto)
        try:
            return int(bruto)
        except ValueError:
            raise EntradaInvalida(f"'{bruto}' não é um número inteiro") from None

    def _escolher_conta(self, texto: str = "Conta") -> ContaDTO:
        contas = self._casos.listar_contas.executar()
        if not contas:
            raise EntradaInvalida("não há contas cadastradas")
        for indice, conta in enumerate(contas, start=1):
            self._saida(linha_conta(indice, conta))
        indice = self._inteiro(f"{texto} (número)")
        if not 1 <= indice <= len(contas):
            raise EntradaInvalida("número de conta fora da lista")
        return contas[indice - 1]

    # ---------- ações ----------

    def _abrir_conta(self) -> None:
        nome = self._perguntar("Nome da conta")
        saldo = self._numero("Saldo inicial")
        self._saida("Limite: 1) sem cheque especial  2) cheque especial  3) teto por lançamento")
        escolha = TIPOS_DE_LIMITE.get(self._perguntar("Tipo de limite") or "1")
        if escolha is None:
            raise EntradaInvalida("tipo de limite deve ser 1, 2 ou 3")
        tipo, precisa_valor = escolha
        valor = self._numero("Valor do limite") if precisa_valor else 0.0
        conta = self._casos.abrir_conta.executar(nome, saldo, tipo, valor)
        self._saida(f"Conta '{conta.nome}' aberta com saldo {moeda(conta.saldo)}.")

    def _listar_contas(self) -> None:
        contas = self._casos.listar_contas.executar()
        if not contas:
            self._saida("Nenhuma conta cadastrada.")
        for indice, conta in enumerate(contas, start=1):
            self._saida(linha_conta(indice, conta))

    def _registrar_lancamento(self) -> None:
        conta = self._escolher_conta()
        descricao = self._perguntar("Descrição")
        valor = self._numero("Valor (positivo = crédito, negativo = débito)")
        data = self._data("Data")
        categoria = self._perguntar("Categoria")
        self._casos.registrar_lancamento.executar(conta.id, descricao, valor, data, categoria)
        self._saida("Lançamento registrado.")

    def _transferir(self) -> None:
        origem = self._escolher_conta("Conta de origem")
        destino = self._escolher_conta("Conta de destino")
        valor = self._numero("Valor")
        data = self._data("Data")
        self._casos.transferir.executar(origem.id, destino.id, valor, data)
        self._saida(f"Transferência de {moeda(valor)} concluída.")

    def _extrato(self) -> None:
        conta = self._escolher_conta()
        mes = self._inteiro("Mês")
        ano = self._inteiro("Ano")
        for linha in texto_extrato(self._casos.consultar_extrato.executar(conta.id, mes, ano)):
            self._saida(linha)

    def _bloquear(self) -> None:
        conta = self._escolher_conta()
        motivo = self._perguntar("Motivo")
        self._casos.bloquear_conta.executar(conta.id, motivo)
        self._saida("Conta bloqueada.")

    def _desbloquear(self) -> None:
        conta = self._escolher_conta()
        self._casos.desbloquear_conta.executar(conta.id)
        self._saida("Conta desbloqueada.")

    def _encerrar(self) -> None:
        conta = self._escolher_conta()
        self._casos.encerrar_conta.executar(conta.id)
        self._saida("Conta encerrada.")

    def _auditoria(self) -> None:
        registros = self._casos.consultar_auditoria.executar()
        if not registros:
            self._saida("Nenhum evento registrado.")
        for r in registros:
            self._saida(f"  {r.ocorrido_em:%d/%m %H:%M:%S}  {r.evento:<20} {r.detalhe}")

    def _falhas(self) -> None:
        falhas = self._casos.consultar_falhas.executar()
        if not falhas:
            self._saida("Nenhuma reação falhou.")
        for f in falhas:
            self._saida(f"  {f.ocorrido_em:%d/%m %H:%M:%S}  {f.evento} -> {f.manipulador}: {f.erro}")
