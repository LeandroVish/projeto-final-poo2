// Página do Controle Financeiro: só chama a API (financeiro/interface/web.py)
// e mostra o resultado. As regras de negócio continuam todas no Python.

const $ = (seletor) => document.querySelector(seletor);
let contas = [];

const moeda = (valor) =>
  valor.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });

const dataBR = (iso) => iso.slice(0, 10).split("-").reverse().join("/");

function escapar(texto) {
  const div = document.createElement("div");
  div.textContent = String(texto);
  return div.innerHTML;
}

function mostrarMensagem(texto, erro = false) {
  const caixa = $("#mensagem");
  caixa.textContent = texto;
  caixa.classList.toggle("erro", erro);
  caixa.hidden = false;
  clearTimeout(mostrarMensagem.timer);
  mostrarMensagem.timer = setTimeout(() => (caixa.hidden = true), 6000);
}

async function api(metodo, caminho, corpo) {
  const opcoes = { method: metodo, headers: {} };
  if (corpo !== undefined) {
    opcoes.headers["Content-Type"] = "application/json";
    opcoes.body = JSON.stringify(corpo);
  }
  let resposta;
  try {
    resposta = await fetch(caminho, opcoes);
  } catch {
    throw new Error("Servidor fora do ar. Rode 'python3 main.py web' de novo.");
  }
  const tipo = resposta.headers.get("content-type") || "";
  if (!tipo.includes("application/json")) {
    throw new Error(
      "A API respondeu com uma página HTML. Inicie a interface com 'python main.py web' na raiz do projeto e abra http://127.0.0.1:8000."
    );
  }
  const dados = await resposta.json();
  if (!resposta.ok) throw new Error(dados.erro || `Erro ${resposta.status}`);
  return dados;
}

// Executa uma ação, mostra sucesso ou erro e atualiza a tela.
async function acao(funcao, sucesso) {
  try {
    await funcao();
    if (sucesso) mostrarMensagem(sucesso);
  } catch (erro) {
    mostrarMensagem(erro.message, true);
  }
  await atualizarTudo();
}

function dadosDoFormulario(form) {
  return Object.fromEntries(new FormData(form).entries());
}

// ---------- contas ----------

function desenharContas() {
  const corpo = $("#contas");
  corpo.innerHTML = "";
  $("#sem-contas").hidden = contas.length > 0;

  for (const conta of contas) {
    const linha = document.createElement("tr");
    const classeSaldo = conta.saldo < 0 ? "valor-negativo" : "valor-positivo";
    linha.innerHTML = `
      <td>${escapar(conta.nome)}</td>
      <td class="${classeSaldo}">${moeda(conta.saldo)}</td>
      <td><span class="estado estado-${escapar(conta.estado)}">${escapar(conta.estado)}</span></td>
      <td>${escapar(conta.politica)}</td>
      <td>${conta.quantidade_lancamentos}</td>
      <td class="acoes"></td>`;
    const celula = linha.querySelector(".acoes");

    if (conta.estado === "ativa") {
      celula.append(botao("Bloquear", "secundario", () => bloquear(conta)));
      celula.append(botao("Encerrar", "perigo", () => encerrar(conta)));
    } else if (conta.estado === "bloqueada") {
      celula.append(botao("Desbloquear", "secundario", () =>
        acao(() => api("POST", `/api/contas/${conta.id}/desbloquear`), `Conta '${conta.nome}' desbloqueada.`)));
      celula.append(botao("Encerrar", "perigo", () => encerrar(conta)));
    }
    corpo.append(linha);
  }

  // Preenche todos os <select> de conta, mantendo o que já estava escolhido.
  for (const select of document.querySelectorAll(".seletor-conta")) {
    const anterior = select.value;
    select.innerHTML = contas
      .map((c) => `<option value="${escapar(c.id)}">${escapar(c.nome)}</option>`)
      .join("");
    if (contas.some((c) => c.id === anterior)) select.value = anterior;
  }
  // Na transferência, sugere uma conta de destino diferente da origem.
  const destino = $('#form-transferencia [name="destino_id"]');
  const origem = $('#form-transferencia [name="origem_id"]');
  if (contas.length > 1 && destino.value === origem.value) destino.selectedIndex = 1;
}

function botao(texto, classe, aoClicar) {
  const b = document.createElement("button");
  b.type = "button";
  b.textContent = texto;
  b.className = `pequeno ${classe}`;
  b.addEventListener("click", aoClicar);
  return b;
}

function bloquear(conta) {
  const motivo = prompt(`Motivo para bloquear '${conta.nome}':`);
  if (motivo === null) return;
  acao(() => api("POST", `/api/contas/${conta.id}/bloquear`, { motivo }), `Conta '${conta.nome}' bloqueada.`);
}

function encerrar(conta) {
  if (!confirm(`Encerrar a conta '${conta.nome}'? Uma conta encerrada não volta a ficar ativa.`)) return;
  acao(() => api("POST", `/api/contas/${conta.id}/encerrar`), `Conta '${conta.nome}' encerrada.`);
}

// ---------- auditoria e falhas ----------

async function desenharAuditoria() {
  const [registros, falhas] = await Promise.all([api("GET", "/api/auditoria"), api("GET", "/api/falhas")]);
  const quando = (iso) => new Date(iso).toLocaleString("pt-BR");

  $("#auditoria").innerHTML = registros.length
    ? registros.slice().reverse()
        .map((r) => `<li>${quando(r.ocorrido_em)} — <code>${escapar(r.evento)}</code> ${escapar(r.detalhe)}</li>`)
        .join("")
    : '<li class="vazio">Nenhum evento registrado.</li>';

  $("#falhas").innerHTML = falhas.length
    ? falhas.slice().reverse()
        .map((f) => `<li>${quando(f.ocorrido_em)} — <code>${escapar(f.evento)}</code> → ${escapar(f.manipulador)}: ${escapar(f.erro)}</li>`)
        .join("")
    : '<li class="vazio">Nenhuma reação falhou.</li>';
}

async function atualizarTudo() {
  try {
    contas = await api("GET", "/api/contas");
    desenharContas();
    await desenharAuditoria();
  } catch (erro) {
    mostrarMensagem(erro.message, true);
  }
}

// ---------- formulários ----------

$("#form-conta").addEventListener("submit", (evento) => {
  evento.preventDefault();
  const form = evento.target;
  const dados = dadosDoFormulario(form);
  acao(async () => {
    await api("POST", "/api/contas", dados);
    form.reset();
    $("#campo-valor-limite").hidden = true;
  }, `Conta '${dados.nome}' aberta.`);
});

$('#form-conta [name="tipo_limite"]').addEventListener("change", (evento) => {
  $("#campo-valor-limite").hidden = evento.target.value === "sem_cheque_especial";
});

$("#form-lancamento").addEventListener("submit", (evento) => {
  evento.preventDefault();
  const form = evento.target;
  const dados = dadosDoFormulario(form);
  // Convenção do sistema: valor positivo = crédito, negativo = débito.
  const valor = Math.abs(Number(dados.valor)) * (dados.tipo === "debito" ? -1 : 1);
  acao(async () => {
    await api("POST", `/api/contas/${dados.conta_id}/lancamentos`, {
      descricao: dados.descricao, valor, data: dados.data, categoria: dados.categoria,
    });
    form.reset();
    preencherDatas();
  }, "Lançamento registrado.");
});

$("#form-transferencia").addEventListener("submit", (evento) => {
  evento.preventDefault();
  const form = evento.target;
  const dados = dadosDoFormulario(form);
  acao(async () => {
    await api("POST", "/api/transferencias", { ...dados, valor: Number(dados.valor) });
    form.reset();
    preencherDatas();
  }, "Transferência feita.");
});

$("#form-extrato").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const { conta_id, mes, ano } = dadosDoFormulario(evento.target);
  try {
    const e = await api("GET", `/api/contas/${conta_id}/extrato?mes=${mes}&ano=${ano}`);
    desenharExtrato(e);
  } catch (erro) {
    mostrarMensagem(erro.message, true);
  }
});

function desenharExtrato(e) {
  const titulo = `<h3>${escapar(e.nome_conta)} — ${String(e.mes).padStart(2, "0")}/${e.ano}</h3>`;
  const linhas = e.lancamentos.map((l) => `
    <tr>
      <td>${dataBR(l.data)}</td>
      <td>${escapar(l.descricao)}</td>
      <td>${escapar(l.categoria)}</td>
      <td class="${l.valor < 0 ? "valor-negativo" : "valor-positivo"}">${moeda(l.valor)}</td>
    </tr>`).join("");
  const tabela = e.lancamentos.length
    ? `<div class="tabela-rolavel"><table>
         <thead><tr><th>Data</th><th>Descrição</th><th>Categoria</th><th>Valor</th></tr></thead>
         <tbody>${linhas}</tbody></table></div>`
    : '<p class="vazio">Sem movimentação no período.</p>';
  const resumo = `
    <div class="resumo-extrato">
      <span>Créditos: <span class="valor-positivo">${moeda(e.creditos)}</span></span>
      <span>Débitos: <span class="valor-negativo">${moeda(e.debitos)}</span></span>
      <span>Saldo do período: <span class="${e.saldo_do_periodo < 0 ? "valor-negativo" : "valor-positivo"}">${moeda(e.saldo_do_periodo)}</span></span>
    </div>`;
  $("#extrato").innerHTML = titulo + tabela + resumo;
}

$("#atualizar-auditoria").addEventListener("click", atualizarTudo);

// ---------- início ----------

function preencherDatas() {
  const hoje = new Date();
  const iso = new Date(hoje.getTime() - hoje.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  for (const campo of document.querySelectorAll('input[type="date"]')) {
    if (!campo.value) campo.value = iso;
  }
  const extrato = $("#form-extrato");
  if (!extrato.mes.value) extrato.mes.value = hoje.getMonth() + 1;
  if (!extrato.ano.value) extrato.ano.value = hoje.getFullYear();
}

preencherDatas();
atualizarTudo();
