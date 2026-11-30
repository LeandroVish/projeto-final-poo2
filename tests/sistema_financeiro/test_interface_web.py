"""Interface web: as rotas chamam os casos de uso e os erros viram códigos HTTP."""

import json
import threading
import urllib.error
import urllib.request

import pytest

from financeiro.composicao import montar_sistema
from financeiro.infraestrutura.notificadores import NotificadorEmMemoria
from financeiro.interface.web import ApiFinanceiro, criar_servidor


@pytest.fixture
def casos():
    with montar_sistema(None, NotificadorEmMemoria()) as sistema:
        yield sistema.casos_de_uso


@pytest.fixture
def api(casos) -> ApiFinanceiro:
    return ApiFinanceiro(casos)


def post(api: ApiFinanceiro, caminho: str, dados: dict | None = None):
    return api.tratar("POST", caminho, json.dumps(dados or {}).encode())


def abrir(api: ApiFinanceiro, nome: str, saldo: float = 0.0, **extra) -> dict:
    status, conta = post(api, "/api/contas", {"nome": nome, "saldo_inicial": saldo, **extra})
    assert status == 201
    return conta


class TestRotas:

    def test_abrir_e_listar_contas(self, api) -> None:
        conta = abrir(api, "Nubank", 100)
        assert conta["nome"] == "Nubank" and conta["saldo"] == 100.0 and conta["estado"] == "ativa"
        status, contas = api.tratar("GET", "/api/contas")
        assert status == 200 and [c["nome"] for c in contas] == ["Nubank"]

    def test_lancamento_e_extrato(self, api) -> None:
        conta = abrir(api, "Nubank", 0)
        caminho = f"/api/contas/{conta['id']}/lancamentos"
        status, lanc = post(api, caminho, {"descricao": "Salário", "valor": 5000, "data": "2026-03-05", "categoria": "Salário"})
        assert status == 201 and lanc["data"] == "2026-03-05"
        post(api, caminho, {"descricao": "Mercado", "valor": "-500,50", "data": "2026-03-12", "categoria": "Alimentação"})

        status, extrato = api.tratar("GET", f"/api/contas/{conta['id']}/extrato?mes=3&ano=2026")
        assert status == 200
        assert extrato["quantidade"] == 2
        assert extrato["saldo_do_periodo"] == pytest.approx(4499.5)
        assert [l["descricao"] for l in extrato["lancamentos"]] == ["Salário", "Mercado"]

    def test_transferencia(self, api) -> None:
        origem = abrir(api, "Nubank", 1000)
        destino = abrir(api, "Carteira", 0)
        status, _ = post(api, "/api/transferencias", {
            "origem_id": origem["id"], "destino_id": destino["id"], "valor": 200, "data": "2026-03-22",
        })
        assert status == 201
        _, contas = api.tratar("GET", "/api/contas")
        assert {c["nome"]: c["saldo"] for c in contas} == {"Nubank": 800.0, "Carteira": 200.0}

    def test_bloquear_desbloquear_encerrar_e_auditoria(self, api) -> None:
        conta = abrir(api, "Nubank")
        base = f"/api/contas/{conta['id']}"
        assert post(api, f"{base}/bloquear", {"motivo": "cartão perdido"})[1]["estado"] == "bloqueada"
        assert post(api, f"{base}/desbloquear")[1]["estado"] == "ativa"
        assert post(api, f"{base}/encerrar")[1]["estado"] == "encerrada"

        status, registros = api.tratar("GET", "/api/auditoria")
        assert status == 200
        assert "ContaBloqueada" in [r["evento"] for r in registros]
        assert api.tratar("GET", "/api/falhas") == (200, [])


class TestErrosViramCodigosHttp:

    def test_conta_inexistente_404(self, api) -> None:
        status, dados = api.tratar("GET", "/api/contas/nao-existe/extrato?mes=3&ano=2026")
        assert status == 404 and "conta não encontrada" in dados["erro"]

    def test_regra_de_negocio_422(self, api) -> None:
        conta = abrir(api, "Nubank", 0)
        status, dados = post(api, f"/api/contas/{conta['id']}/lancamentos", {
            "descricao": "Notebook", "valor": -4000, "data": "2026-03-25", "categoria": "Eletrônicos",
        })
        assert status == 422 and dados["erro"].startswith("Não foi possível concluir")

    def test_transicao_invalida_422(self, api) -> None:
        conta = abrir(api, "Nubank")
        post(api, f"/api/contas/{conta['id']}/encerrar")
        status, _ = post(api, f"/api/contas/{conta['id']}/desbloquear")
        assert status == 422

    @pytest.mark.parametrize(
        "dados, trecho",
        [
            ({"descricao": "X", "valor": "abc", "data": "2026-03-01", "categoria": "Y"}, "número"),
            ({"descricao": "X", "valor": 10, "data": "01/03/2026", "categoria": "Y"}, "data"),
            ({"valor": 10, "data": "2026-03-01", "categoria": "Y"}, "obrigatório"),
            ({"descricao": "X", "valor": True, "data": "2026-03-01", "categoria": "Y"}, "número"),
        ],
    )
    def test_entrada_invalida_400(self, api, dados, trecho) -> None:
        conta = abrir(api, "Nubank")
        status, resposta = post(api, f"/api/contas/{conta['id']}/lancamentos", dados)
        assert status == 400 and trecho in resposta["erro"]

    def test_json_quebrado_400(self, api) -> None:
        status, dados = api.tratar("POST", "/api/contas", b"{nao e json")
        assert status == 400 and "JSON" in dados["erro"]

    def test_extrato_sem_mes_400(self, api) -> None:
        conta = abrir(api, "Nubank")
        assert api.tratar("GET", f"/api/contas/{conta['id']}/extrato?ano=2026")[0] == 400

    def test_rota_desconhecida_404(self, api) -> None:
        assert api.tratar("GET", "/api/nada")[0] == 404
        assert api.tratar("DELETE", "/api/contas")[0] == 404


class TestServidorHttp:
    """Sobe o servidor de verdade numa porta livre e faz requisições HTTP."""

    @pytest.fixture
    def endereco(self, casos):
        servidor = criar_servidor(casos, porta=0)
        thread = threading.Thread(target=servidor.serve_forever, daemon=True)
        thread.start()
        yield f"http://127.0.0.1:{servidor.server_port}"
        servidor.shutdown()
        servidor.server_close()

    def test_serve_a_pagina_e_os_arquivos(self, endereco) -> None:
        for caminho, trecho in [("/", "<title>Controle Financeiro"), ("/estilo.css", ":root"), ("/app.js", "/api/contas")]:
            with urllib.request.urlopen(endereco + caminho) as resposta:
                assert resposta.status == 200
                assert trecho in resposta.read().decode("utf-8")

    def test_api_por_http(self, endereco) -> None:
        pedido = urllib.request.Request(
            endereco + "/api/contas",
            data=json.dumps({"nome": "Nubank", "saldo_inicial": 50}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(pedido) as resposta:
            assert resposta.status == 201
            assert json.loads(resposta.read())["nome"] == "Nubank"

        with pytest.raises(urllib.error.HTTPError) as erro:
            urllib.request.urlopen(endereco + "/api/contas/x/extrato?mes=1&ano=2026")
        assert erro.value.code == 404
