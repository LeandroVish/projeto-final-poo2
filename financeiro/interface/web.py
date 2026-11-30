"""Interface web simples: uma página (HTML, CSS e JS) e uma API JSON.

Usa só a biblioteca padrão (http.server), então não precisa instalar nada.
Assim como o menu de terminal, só conversa com os casos de uso: recebe
`CasosDeUso` pronto da raiz de composição e traduz os erros para HTTP.

    ContaNaoEncontrada -> 404
    ErroDeNegocio      -> 422 (regra de negócio recusou a operação)
    EntradaInvalida    -> 400 (JSON, número ou data mal preenchidos)

`ApiFinanceiro` não depende de HTTP: recebe método, caminho e corpo e devolve
(status, dados). Isso permite testar as rotas sem subir servidor.
"""

import json
import re
import webbrowser
from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from financeiro.aplicacao.casos_de_uso import CasosDeUso
from financeiro.aplicacao.erros import ContaNaoEncontrada, ErroDeNegocio

PASTA_ESTATICA = Path(__file__).parent / "static"
ARQUIVOS_ESTATICOS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/estilo.css": ("estilo.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}

Resposta = tuple[int, Any]


class EntradaInvalida(Exception):
    """Dado mal preenchido no formulário: problema do meio (HTTP), não do negócio."""


def para_json(valor: Any) -> Any:
    """Converte DTOs (dataclasses), datas e listas em algo que o json entende."""
    if is_dataclass(valor) and not isinstance(valor, type):
        return para_json(asdict(valor))
    if isinstance(valor, dict):
        return {chave: para_json(v) for chave, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [para_json(v) for v in valor]
    if isinstance(valor, (date, datetime)):
        return valor.isoformat()
    return valor


# ---------- leitura dos campos enviados pela página ----------

def _texto(dados: dict, campo: str, obrigatorio: bool = True) -> str:
    valor = dados.get(campo, "")
    if not isinstance(valor, str):
        raise EntradaInvalida(f"campo '{campo}' deve ser texto")
    valor = valor.strip()
    if obrigatorio and not valor:
        raise EntradaInvalida(f"campo '{campo}' é obrigatório")
    return valor


def _numero(dados: dict, campo: str, padrao: float | None = None) -> float:
    valor = dados.get(campo)
    if valor in (None, "") and padrao is not None:
        return padrao
    if isinstance(valor, bool):
        raise EntradaInvalida(f"campo '{campo}' deve ser um número")
    if isinstance(valor, (int, float)):
        return float(valor)
    try:
        return float(str(valor).replace(",", "."))
    except ValueError:
        raise EntradaInvalida(f"campo '{campo}' deve ser um número") from None


def _data(dados: dict, campo: str) -> date:
    try:
        return date.fromisoformat(_texto(dados, campo))
    except ValueError:
        raise EntradaInvalida(f"campo '{campo}' deve ser uma data (AAAA-MM-DD)") from None


def _inteiro(consulta: dict[str, list[str]], campo: str) -> int:
    try:
        return int(consulta[campo][0])
    except (KeyError, IndexError, ValueError):
        raise EntradaInvalida(f"parâmetro '{campo}' deve ser um número inteiro") from None


class ApiFinanceiro:
    """Rotas da API. Cada rota chama exatamente um caso de uso."""

    _ROTA_DA_CONTA = re.compile(r"^/api/contas/([^/]+)/(lancamentos|bloquear|desbloquear|encerrar|extrato)$")

    def __init__(self, casos: CasosDeUso) -> None:
        self._casos = casos

    def tratar(self, metodo: str, caminho: str, corpo: bytes = b"") -> Resposta:
        partes = urlsplit(caminho)
        consulta = parse_qs(partes.query)
        try:
            dados = self._ler_corpo(corpo) if metodo == "POST" else {}
            status, resultado = self._rotear(metodo, partes.path, dados, consulta)
            return status, para_json(resultado)
        except ContaNaoEncontrada as erro:
            return 404, {"erro": f"Não foi possível concluir: {erro}"}
        except ErroDeNegocio as erro:
            return 422, {"erro": f"Não foi possível concluir: {erro}"}
        except EntradaInvalida as erro:
            return 400, {"erro": f"Entrada inválida: {erro}"}

    @staticmethod
    def _ler_corpo(corpo: bytes) -> dict:
        if not corpo:
            return {}
        try:
            dados = json.loads(corpo.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise EntradaInvalida("o corpo da requisição não é um JSON válido") from None
        if not isinstance(dados, dict):
            raise EntradaInvalida("o corpo da requisição deve ser um objeto JSON")
        return dados

    def _rotear(self, metodo: str, caminho: str, dados: dict, consulta: dict) -> Resposta:
        c = self._casos
        if caminho == "/api/contas" and metodo == "GET":
            return 200, c.listar_contas.executar()
        if caminho == "/api/contas" and metodo == "POST":
            return 201, c.abrir_conta.executar(
                _texto(dados, "nome"),
                _numero(dados, "saldo_inicial", 0.0),
                _texto(dados, "tipo_limite", obrigatorio=False) or "sem_cheque_especial",
                _numero(dados, "valor_limite", 0.0),
            )
        if caminho == "/api/transferencias" and metodo == "POST":
            c.transferir.executar(
                _texto(dados, "origem_id"),
                _texto(dados, "destino_id"),
                _numero(dados, "valor"),
                _data(dados, "data"),
                _texto(dados, "descricao", obrigatorio=False) or "Transferência",
            )
            return 201, {"ok": True}
        if caminho == "/api/auditoria" and metodo == "GET":
            return 200, c.consultar_auditoria.executar()
        if caminho == "/api/falhas" and metodo == "GET":
            return 200, c.consultar_falhas.executar()

        rota = self._ROTA_DA_CONTA.match(caminho)
        if rota:
            conta_id, acao = rota.groups()
            if acao == "extrato" and metodo == "GET":
                return 200, c.consultar_extrato.executar(
                    conta_id, _inteiro(consulta, "mes"), _inteiro(consulta, "ano")
                )
            if acao == "lancamentos" and metodo == "POST":
                return 201, c.registrar_lancamento.executar(
                    conta_id,
                    _texto(dados, "descricao"),
                    _numero(dados, "valor"),
                    _data(dados, "data"),
                    _texto(dados, "categoria"),
                )
            if acao == "bloquear" and metodo == "POST":
                return 200, c.bloquear_conta.executar(conta_id, _texto(dados, "motivo"))
            if acao == "desbloquear" and metodo == "POST":
                return 200, c.desbloquear_conta.executar(conta_id)
            if acao == "encerrar" and metodo == "POST":
                return 200, c.encerrar_conta.executar(conta_id)
        return 404, {"erro": f"rota não encontrada: {metodo} {caminho}"}


def criar_servidor(casos: CasosDeUso, porta: int = 8000) -> HTTPServer:
    """Servidor de uma thread só: a conexão SQLite é usada sempre pela mesma thread."""
    api = ApiFinanceiro(casos)

    class Manipulador(BaseHTTPRequestHandler):

        def do_GET(self) -> None:
            caminho = urlsplit(self.path).path
            # Navegadores costumam pedir o favicon automaticamente. Como a
            # interface ainda não tem um ícone, responda sem conteúdo em vez
            # de registrar um 404 no console.
            if caminho == "/favicon.ico":
                self._enviar(204, b"", "image/x-icon")
                return
            if caminho in ARQUIVOS_ESTATICOS:
                arquivo, tipo = ARQUIVOS_ESTATICOS[caminho]
                self._enviar(200, (PASTA_ESTATICA / arquivo).read_bytes(), tipo)
            else:
                self._responder_api("GET")

        def do_POST(self) -> None:
            self._responder_api("POST")

        def _responder_api(self, metodo: str) -> None:
            tamanho = int(self.headers.get("Content-Length") or 0)
            corpo = self.rfile.read(tamanho) if tamanho else b""
            status, dados = api.tratar(metodo, self.path, corpo)
            conteudo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
            self._enviar(status, conteudo, "application/json; charset=utf-8")

        def _enviar(self, status: int, conteudo: bytes, tipo: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(conteudo)))
            self.end_headers()
            self.wfile.write(conteudo)

        def log_message(self, *_: object) -> None:
            pass  # não polui o terminal com cada requisição

    return HTTPServer(("127.0.0.1", porta), Manipulador)


def executar_servidor(casos: CasosDeUso, porta: int = 8000, abrir_navegador: bool = True) -> None:
    servidor = criar_servidor(casos, porta)
    endereco = f"http://127.0.0.1:{servidor.server_port}"
    print(f"Interface web em {endereco}  (Ctrl+C para encerrar)")
    if abrir_navegador:
        webbrowser.open(endereco)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor encerrado.")
    finally:
        servidor.server_close()
