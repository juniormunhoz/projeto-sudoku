/* ==========================================================
   LÓGICA DA INTERFACE — SUDOKU POR COLORAÇÃO DE GRAFOS
   ========================================================== */

const PALETA_CORES = {
  0: "#EFECE4",
  1: "#D94F3D",
  2: "#D97E26",
  3: "#C29B1E",
  4: "#2F855A",
  5: "#1D8287",
  6: "#2B6CB0",
  7: "#4E59C9",
  8: "#A63A76",
  9: "#7A5230",
};

const DESCRICOES_ALGORITMOS = {
  mrv: "Escolhe sempre o vértice não colorido com menos cores disponíveis (heurística do vértice mais restrito).",
  dsatur: "Prioriza o vértice com maior saturação de cores (desempatando pelo maior grau de vizinhos livres) e poda becos sem saída antecipadamente.",
  sequencial: "Percorre os vértices vazios na ordem fixa da matriz (linha por linha), sem heurística de escolha.",
};

// Estado central da aplicação
const estado = {
  pistas: criarMatrizVazia(),
  atual: criarMatrizVazia(),
  origem: criarMatrizOrigem(), // "pista" | "algoritmo" | "manual" | "vazio"
  selecionada: { l: 4, c: 4 },
  conflitos: new Set(),
  modoCores: false,
  modoGrafo: "vizinhanca", // "vizinhanca" | "completo"
  animando: false,
  timerAnimacao: null,
  solucaoFinalPendente: null,
  celulaAnimando: null, // { l, c, acao }
  urlImagemNetworkx: null,
};

// Referências dos elementos DOM
const el = {
  sliderPistas: document.getElementById("slider-pistas"),
  inputPistas: document.getElementById("input-pistas"),
  selectAlgoritmo: document.getElementById("select-algoritmo"),
  btnGerar: document.getElementById("btn-gerar"),
  btnResolver: document.getElementById("btn-resolver"),
  btnAnimar: document.getElementById("btn-animar"),
  btnLimpar: document.getElementById("btn-limpar"),
  btnValidar: document.getElementById("btn-validar"),
  btnUnicidade: document.getElementById("btn-unicidade"),
  btnComparar: document.getElementById("btn-comparar"),
  btnExportarNetworkx: document.getElementById("btn-exportar-networkx"),
  btnModoVizinhanca: document.getElementById("btn-modo-vizinhanca"),
  btnModoCompleto: document.getElementById("btn-modo-completo"),
  toggleModoCores: document.getElementById("toggle-modo-cores"),
  tabuleiro: document.getElementById("tabuleiro-sudoku"),
  statusTabuleiro: document.getElementById("status-tabuleiro"),
  infoVertice: document.getElementById("info-vertice-selecionado"),
  tecladoBotoes: document.getElementById("teclado-botoes"),
  barraAnimacao: document.getElementById("barra-animacao"),
  animacaoTexto: document.getElementById("animacao-texto"),
  animacaoContador: document.getElementById("animacao-contador"),
  selectVelocidade: document.getElementById("select-velocidade"),
  btnPararAnimacao: document.getElementById("btn-parar-animacao"),
  metricaTempo: document.getElementById("metrica-tempo"),
  metricaTentativas: document.getElementById("metrica-tentativas"),
  metricaRetrocessos: document.getElementById("metrica-retrocessos"),
  metricaPistas: document.getElementById("metrica-pistas"),
  caixaValidacao: document.getElementById("caixa-validacao"),
  textoValidacao: document.getElementById("texto-validacao"),
  textoUnicidade: document.getElementById("texto-unicidade"),
  formulaConjuntos: document.getElementById("formula-conjuntos"),
  chipsCores: document.getElementById("chips-cores-disponiveis"),
  descricaoAlgoritmo: document.getElementById("descricao-algoritmo"),
  svgGrafo: document.getElementById("svg-grafo"),
  legendaGrafoTexto: document.getElementById("legenda-grafo-texto"),
  previewNetworkx: document.getElementById("preview-networkx"),
  imgNetworkx: document.getElementById("img-networkx"),
  linkDownloadPng: document.getElementById("link-download-png"),
  resultadoComparacao: document.getElementById("resultado-comparacao"),
  rodapeAlgoritmo: document.getElementById("rodape-algoritmo"),
};

// ==========================================================
// 1. FUNÇÕES AUXILIARES DE MATRIZ E GRAFO NO CLIENTE
// ==========================================================
function criarMatrizVazia() {
  return Array.from({ length: 9 }, () => Array(9).fill(0));
}

function criarMatrizOrigem() {
  return Array.from({ length: 9 }, () => Array(9).fill("vazio"));
}

function clonarMatriz(matriz) {
  return matriz.map((linha) => [...linha]);
}

function chaveCelula(l, c) {
  return `${l},${c}`;
}

function saoVizinhos(l1, c1, l2, c2) {
  if (l1 === l2 && c1 === c2) return false;
  if (l1 === l2 || c1 === c2) return true;
  return Math.floor(l1 / 3) === Math.floor(l2 / 3) && Math.floor(c1 / 3) === Math.floor(c2 / 3);
}

function calcularConflitosLocais(matriz) {
  const conflitos = new Set();
  for (let l = 0; l < 9; l++) {
    for (let c = 0; c < 9; c++) {
      const val = matriz[l][c];
      if (val === 0) continue;

      for (let i = 0; i < 9; i++) {
        if (i !== c && matriz[l][i] === val) {
          conflitos.add(chaveCelula(l, c));
          conflitos.add(chaveCelula(l, i));
        }
        if (i !== l && matriz[i][c] === val) {
          conflitos.add(chaveCelula(l, c));
          conflitos.add(chaveCelula(i, c));
        }
      }

      const bl = Math.floor(l / 3) * 3;
      const bc = Math.floor(c / 3) * 3;
      for (let r = bl; r < bl + 3; r++) {
        for (let k = bc; k < bc + 3; k++) {
          if ((r !== l || k !== c) && matriz[r][k] === val) {
            conflitos.add(chaveCelula(l, c));
            conflitos.add(chaveCelula(r, k));
          }
        }
      }
    }
  }
  return conflitos;
}

function calcularCoresDisponiveis(l, c) {
  const usadas = new Set();
  for (let i = 0; i < 9; i++) {
    if (i !== c && estado.atual[l][i] !== 0) usadas.add(estado.atual[l][i]);
    if (i !== l && estado.atual[i][c] !== 0) usadas.add(estado.atual[i][c]);
  }
  const bl = Math.floor(l / 3) * 3;
  const bc = Math.floor(c / 3) * 3;
  for (let r = bl; r < bl + 3; r++) {
    for (let k = bc; k < bc + 3; k++) {
      if ((r !== l || k !== c) && estado.atual[r][k] !== 0) {
        usadas.add(estado.atual[r][k]);
      }
    }
  }

  const livres = [];
  for (let cor = 1; cor <= 9; cor++) {
    if (!usadas.has(cor)) livres.push(cor);
  }
  return { livres, usadas: Array.from(usadas).sort((a, b) => a - b) };
}

function contarPistasEVazias() {
  let pistas = 0;
  let vazias = 0;
  for (let l = 0; l < 9; l++) {
    for (let c = 0; c < 9; c++) {
      if (estado.pistas[l][c] !== 0) pistas++;
      if (estado.atual[l][c] === 0) vazias++;
    }
  }
  return { pistas, vazias };
}

// ==========================================================
// 2. RENDERIZAÇÃO DO TABULEIRO 9x9 E PAINEL DE TEORIA
// ==========================================================
function construirGradeTabuleiro() {
  el.tabuleiro.innerHTML = "";
  for (let l = 0; l < 9; l++) {
    for (let c = 0; c < 9; c++) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "celula";
      btn.dataset.l = l;
      btn.dataset.c = c;
      btn.setAttribute("role", "gridcell");
      btn.setAttribute("aria-label", `Linha ${l + 1}, coluna ${c + 1}`);

      if (c === 2 || c === 5) btn.classList.add("borda-dir-bloco");
      if (l === 2 || l === 5) btn.classList.add("borda-inf-bloco");
      if (c === 8) btn.classList.add("ultima-col");
      if (l === 8) btn.classList.add("ultima-lin");

      btn.addEventListener("click", () => selecionarCelula(l, c));
      el.tabuleiro.appendChild(btn);
    }
  }
}

function renderizarTabuleiro() {
  estado.conflitos = calcularConflitosLocais(estado.atual);
  el.tabuleiro.classList.toggle("modo-cores", estado.modoCores);

  const sel = estado.selecionada;
  const valorSelecionado = sel ? estado.atual[sel.l][sel.c] : 0;
  const botoes = el.tabuleiro.children;

  for (let l = 0; l < 9; l++) {
    for (let c = 0; c < 9; c++) {
      const cel = botoes[l * 9 + c];
      const val = estado.atual[l][c];
      const origem = estado.origem[l][c];
      const chave = chaveCelula(l, c);

      cel.textContent = val === 0 ? "" : String(val);
      cel.dataset.cor = String(val);

      cel.classList.remove(
        "pista",
        "algoritmo",
        "manual",
        "selecionada",
        "vizinho",
        "mesmo-valor",
        "conflito",
        "animando-colorir",
        "animando-retroceder"
      );

      if (origem === "pista") cel.classList.add("pista");
      else if (origem === "algoritmo") cel.classList.add("algoritmo");
      else if (origem === "manual") cel.classList.add("manual");

      if (sel) {
        if (sel.l === l && sel.c === c) {
          cel.classList.add("selecionada");
        } else if (saoVizinhos(sel.l, sel.c, l, c)) {
          cel.classList.add("vizinho");
        } else if (valorSelecionado !== 0 && val === valorSelecionado) {
          cel.classList.add("mesmo-valor");
        }
      }

      if (estado.conflitos.has(chave)) {
        cel.classList.add("conflito");
      }

      if (estado.celulaAnimando && estado.celulaAnimando.l === l && estado.celulaAnimando.c === c) {
        cel.classList.add(
          estado.celulaAnimando.acao === "retroceder" ? "animando-retroceder" : "animando-colorir"
        );
      }

      if (estado.modoCores && val !== 0) {
        cel.style.backgroundColor = PALETA_CORES[val];
      } else {
        cel.style.backgroundColor = "";
      }
    }
  }

  atualizarPainelVerticeSelecionado();
  renderizarGrafoSVG();

  const { pistas, vazias } = contarPistasEVazias();
  el.metricaPistas.textContent = `${pistas} / ${vazias}`;
}

function atualizarPainelVerticeSelecionado() {
  const { l, c } = estado.selecionada;
  const ehPista = estado.origem[l][c] === "pista";
  const valorAtual = estado.atual[l][c];
  const { livres, usadas } = calcularCoresDisponiveis(l, c);

  if (ehPista) {
    el.infoVertice.textContent = `Vértice (${l + 1}, ${c + 1}) é pista inicial fixa (cor ${valorAtual}).`;
  } else {
    el.infoVertice.textContent = `Vértice (${l + 1}, ${c + 1}) selecionado · ${livres.length} cor(es) disponível(is).`;
  }

  // Destaca no teclado numérico as cores matematicamente livres para o vértice
  const livresSet = new Set(livres);
  el.tecladoBotoes.querySelectorAll(".btn-num").forEach((btn) => {
    const num = Number(btn.dataset.valor);
    btn.classList.toggle("disponivel", !ehPista && num >= 1 && livresSet.has(num));
  });

  // Atualiza a explicação de Teoria dos Conjuntos na aba de Métricas
  const usadasTexto = usadas.length > 0 ? `{${usadas.join(", ")}}` : "∅";
  const livresTexto = livres.length > 0 ? `{${livres.join(", ")}}` : "∅";
  el.formulaConjuntos.innerHTML =
    `Vértice <code>(${l + 1}, ${c + 1})</code> · ` +
    `Vizinhos usam <code>${usadasTexto}</code> → Livres: <code>${livresTexto}</code>`;

  el.chipsCores.innerHTML = "";
  if (livres.length === 0) {
    const aviso = document.createElement("span");
    aviso.className = "texto-apoio";
    aviso.textContent = "Nenhuma cor livre disponível neste estado.";
    el.chipsCores.appendChild(aviso);
  } else {
    livres.forEach((cor) => {
      const chip = document.createElement("span");
      chip.className = "chip-cor";
      chip.style.backgroundColor = PALETA_CORES[cor];
      chip.textContent = String(cor);
      el.chipsCores.appendChild(chip);
    });
  }
}

function atualizarCaixaValidacao(tipo, mensagem) {
  el.caixaValidacao.classList.remove("sucesso", "erro", "aviso");
  if (tipo) el.caixaValidacao.classList.add(tipo);
  el.textoValidacao.textContent = mensagem;
}

function selecionarCelula(l, c) {
  estado.selecionada = { l, c };
  renderizarTabuleiro();
}

function inserirValorManual(valor) {
  if (estado.animando) return;
  const { l, c } = estado.selecionada;

  if (estado.origem[l][c] === "pista") {
    atualizarCaixaValidacao("aviso", `A célula (${l + 1}, ${c + 1}) é uma pista inicial e não pode ser alterada.`);
    return;
  }

  estado.atual[l][c] = valor;
  estado.origem[l][c] = valor === 0 ? "vazio" : "manual";
  renderizarTabuleiro();

  if (estado.conflitos.size > 0) {
    atualizarCaixaValidacao("erro", "Conflito de adjacência detectado! Dois vértices vizinhos compartilham a mesma cor.");
  } else {
    const { vazias } = contarPistasEVazias();
    if (vazias === 0) {
      atualizarCaixaValidacao("sucesso", "Parabéns! Você completou uma coloração própria válida para todos os 81 vértices!");
    } else {
      atualizarCaixaValidacao("", `Modo manual ativo · faltam ${vazias} vértice(s) sem cor.`);
    }
  }
}

// ==========================================================
// 3. VISUALIZAÇÃO INTERATIVA DO GRAFO G = (V, E) EM SVG
// ==========================================================
function posicaoVerticeSVG(l, c) {
  const margem = 34;
  const passo = 42;
  const folgaBloco = 18;
  const x = margem + c * passo + Math.floor(c / 3) * folgaBloco;
  const y = margem + l * passo + Math.floor(l / 3) * folgaBloco;
  return { x, y };
}

function criarElementoSVG(tag, attrs = {}) {
  const elem = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) {
    elem.setAttribute(k, String(v));
  }
  return elem;
}

function criarCaminhoCurvo(p1, p2, curvatura) {
  const mx = (p1.x + p2.x) / 2;
  const my = (p1.y + p2.y) / 2;
  const dx = p2.x - p1.x;
  const dy = p2.y - p1.y;
  const cx = mx - dy * curvatura;
  const cy = my + dx * curvatura;
  return `M ${p1.x} ${p1.y} Q ${cx} ${cy} ${p2.x} ${p2.y}`;
}

function renderizarGrafoSVG() {
  const svg = el.svgGrafo;
  svg.innerHTML = "";

  const foco = estado.selecionada;

  // Molduras dos 9 blocos 3x3 no fundo do grafo
  const grupoBlocos = criarElementoSVG("g");
  for (let bl = 0; bl < 3; bl++) {
    for (let bc = 0; bc < 3; bc++) {
      const pIni = posicaoVerticeSVG(bl * 3, bc * 3);
      const pFim = posicaoVerticeSVG(bl * 3 + 2, bc * 3 + 2);
      grupoBlocos.appendChild(
        criarElementoSVG("rect", {
          x: pIni.x - 19,
          y: pIni.y - 19,
          width: pFim.x - pIni.x + 38,
          height: pFim.y - pIni.y + 38,
          rx: 9,
          fill: "#ffffff",
          stroke: "#e2ddd1",
          "stroke-width": 1.2,
        })
      );
    }
  }
  svg.appendChild(grupoBlocos);

  // Arestas
  const grupoArestas = criarElementoSVG("g", { fill: "none" });

  if (estado.modoGrafo === "vizinhanca") {
    const pFoco = posicaoVerticeSVG(foco.l, foco.c);
    el.legendaGrafoTexto.textContent =
      `Destacando o vértice (${foco.l + 1}, ${foco.c + 1}) e suas 20 arestas adjacentes (8 linha, 8 coluna, 4 bloco).`;

    for (let l = 0; l < 9; l++) {
      for (let c = 0; c < 9; c++) {
        if (!saoVizinhos(foco.l, foco.c, l, c)) continue;
        const pViz = posicaoVerticeSVG(l, c);

        let corAresta = "#2F855A";
        let curvatura = 0.08;
        if (l === foco.l) {
          corAresta = "#D94F3D";
          curvatura = c > foco.c ? -0.18 : 0.18;
        } else if (c === foco.c) {
          corAresta = "#2B6CB0";
          curvatura = l > foco.l ? 0.18 : -0.18;
        }

        grupoArestas.appendChild(
          criarElementoSVG("path", {
            d: criarCaminhoCurvo(pFoco, pViz, curvatura),
            stroke: corAresta,
            "stroke-width": 1.8,
            "stroke-opacity": 0.78,
          })
        );
      }
    }
  } else {
    el.legendaGrafoTexto.textContent =
      "Exibindo todas as 810 arestas do grafo completo G = (V, E). Clique em um vértice para inspecioná-lo.";

    for (let l1 = 0; l1 < 9; l1++) {
      for (let c1 = 0; c1 < 9; c1++) {
        const p1 = posicaoVerticeSVG(l1, c1);
        for (let l2 = l1; l2 < 9; l2++) {
          for (let c2 = 0; c2 < 9; c2++) {
            if (l2 === l1 && c2 <= c1) continue;
            if (!saoVizinhos(l1, c1, l2, c2)) continue;
            const p2 = posicaoVerticeSVG(l2, c2);

            let cor = "#4C9A70";
            let curv = 0;
            if (l1 === l2) {
              cor = "#C86A5B";
              curv = Math.abs(c2 - c1) > 1 ? 0.13 : 0;
            } else if (c1 === c2) {
              cor = "#5B84B1";
              curv = Math.abs(l2 - l1) > 1 ? 0.13 : 0;
            }

            grupoArestas.appendChild(
              criarElementoSVG("path", {
                d: curv === 0 ? `M ${p1.x} ${p1.y} L ${p2.x} ${p2.y}` : criarCaminhoCurvo(p1, p2, curv),
                stroke: cor,
                "stroke-width": 0.7,
                "stroke-opacity": 0.24,
              })
            );
          }
        }
      }
    }
  }
  svg.appendChild(grupoArestas);

  // Vértices
  const grupoVertices = criarElementoSVG("g");
  for (let l = 0; l < 9; l++) {
    for (let c = 0; c < 9; c++) {
      const p = posicaoVerticeSVG(l, c);
      const val = estado.atual[l][c];
      const ehFoco = l === foco.l && c === foco.c;
      const ehVizinho = saoVizinhos(foco.l, foco.c, l, c);
      const ehPista = estado.origem[l][c] === "pista";

      const opacidade =
        estado.modoGrafo === "vizinhanca" && !ehFoco && !ehVizinho ? 0.28 : 1;

      const gNo = criarElementoSVG("g", {
        class: "vertice-svg",
        opacity: opacidade,
      });
      gNo.addEventListener("click", () => selecionarCelula(l, c));

      gNo.appendChild(
        criarElementoSVG("circle", {
          cx: p.x,
          cy: p.y,
          r: ehFoco ? 14 : 12,
          fill: PALETA_CORES[val],
          stroke: ehFoco ? "#111318" : ehPista ? "#1A1D23" : val === 0 ? "#CBC4B5" : "#FFFFFF",
          "stroke-width": ehFoco ? 2.8 : ehPista ? 2.1 : 1.2,
        })
      );

      if (val !== 0) {
        const txt = criarElementoSVG("text", {
          x: p.x,
          y: p.y + 4,
          "text-anchor": "middle",
          "font-family": "JetBrains Mono, monospace",
          "font-size": ehFoco ? 11.5 : 10.5,
          "font-weight": ehPista ? 700 : 600,
          fill: "#ffffff",
        });
        txt.textContent = String(val);
        gNo.appendChild(txt);
      }

      grupoVertices.appendChild(gNo);
    }
  }
  svg.appendChild(grupoVertices);
}

// ==========================================================
// 4. CHAMADAS À API PYTHON (FASTAPI)
// ==========================================================
function sincronizarPistas(valor) {
  let qtd = parseInt(valor, 10);
  if (Number.isNaN(qtd)) qtd = 32;
  qtd = Math.max(17, Math.min(81, qtd));

  el.sliderPistas.value = String(qtd);
  el.inputPistas.value = String(qtd);

  document.querySelectorAll(".btn-atalho").forEach((btn) => {
    btn.classList.toggle("ativo", Number(btn.dataset.pistas) === qtd);
  });

  return qtd;
}

function pararAnimacao(aplicarFinal = false) {
  if (estado.timerAnimacao) {
    clearTimeout(estado.timerAnimacao);
    estado.timerAnimacao = null;
  }
  estado.animando = false;
  estado.celulaAnimando = null;
  el.barraAnimacao.classList.add("oculto");
  definirBotoesOcupados(false);

  if (aplicarFinal && estado.solucaoFinalPendente) {
    aplicarSolucaoCompleta(estado.solucaoFinalPendente);
    estado.solucaoFinalPendente = null;
  } else {
    renderizarTabuleiro();
  }
}

function definirBotoesOcupados(ocupado, incluirAnalise = false) {
  el.btnGerar.disabled = ocupado;
  el.btnResolver.disabled = ocupado;
  el.btnAnimar.disabled = ocupado;
  el.btnLimpar.disabled = ocupado;

  if (incluirAnalise) {
    el.btnValidar.disabled = ocupado;
    el.btnUnicidade.disabled = ocupado;
    el.btnComparar.disabled = ocupado;
    el.btnExportarNetworkx.disabled = ocupado;
  }
}

function aplicarSolucaoCompleta(matrizSolucao) {
  for (let l = 0; l < 9; l++) {
    for (let c = 0; c < 9; c++) {
      estado.atual[l][c] = matrizSolucao[l][c];
      estado.origem[l][c] = estado.pistas[l][c] !== 0 ? "pista" : "algoritmo";
    }
  }
  renderizarTabuleiro();
}

async function gerarNovoTabuleiro() {
  pararAnimacao(false);
  const qtdPistas = sincronizarPistas(el.inputPistas.value);
  definirBotoesOcupados(true);
  el.statusTabuleiro.textContent = "Gerando tabuleiro válido...";

  try {
    const dados = await MotorPython.chamarJson(
      "gerar",
      { qtd_pistas: qtdPistas },
      "Falha ao gerar tabuleiro."
    );

    estado.pistas = clonarMatriz(dados.tabuleiro);
    estado.atual = clonarMatriz(dados.tabuleiro);
    estado.origem = criarMatrizOrigem();
    for (let l = 0; l < 9; l++) {
      for (let c = 0; c < 9; c++) {
        estado.origem[l][c] = estado.pistas[l][c] !== 0 ? "pista" : "vazio";
      }
    }

    el.metricaTempo.textContent = "—";
    el.metricaTentativas.textContent = "—";
    el.metricaRetrocessos.textContent = "—";
    el.textoUnicidade.textContent =
      "Clique em 'Verificar unicidade' para testar se este tabuleiro possui solução única.";
    el.resultadoComparacao.innerHTML =
      '<p class="estado-vazio">Tabuleiro atualizado. Clique em <strong>Executar comparação</strong> para comparar as 3 heurísticas.</p>';
    el.previewNetworkx.classList.add("oculto");
    el.statusTabuleiro.textContent = `Tabuleiro gerado com ${qtdPistas} pistas iniciais válidas.`;

    atualizarCaixaValidacao(
      "",
      `Pronto para resolver (${qtdPistas} vértices pré-coloridos e ${81 - qtdPistas} vértices vazios).`
    );

    renderizarTabuleiro();
  } catch (erro) {
    el.statusTabuleiro.textContent = "Não foi possível gerar um novo tabuleiro.";
    atualizarCaixaValidacao("erro", erro.message);
  } finally {
    definirBotoesOcupados(false);
  }
}

async function executarResolucao(comAnimacao = false) {
  pararAnimacao(false);
  const algoritmo = el.selectAlgoritmo.value;
  definirBotoesOcupados(true);
  el.statusTabuleiro.textContent = comAnimacao
    ? "Calculando passos de coloração..."
    : "Executando algoritmo de coloração...";

  try {
    const dados = await MotorPython.chamarJson(
      "resolver",
      {
        tabuleiro: estado.pistas,
        algoritmo,
        registrar_passos: comAnimacao,
      },
      "Falha ao resolver tabuleiro."
    );

    el.metricaTempo.textContent = `${dados.tempo_ms.toFixed(2)} ms`;
    el.metricaTentativas.textContent = dados.tentativas.toLocaleString("pt-BR");
    el.metricaRetrocessos.textContent = dados.retrocessos.toLocaleString("pt-BR");

    if (!dados.resolvido) {
      const msg = dados.limite_atingido
        ? `${dados.nome_algoritmo} atingiu o limite de tentativas sem concluir. Tente MRV ou DSATUR.`
        : dados.validacao.mensagem;
      atualizarCaixaValidacao("aviso", msg);
      el.statusTabuleiro.textContent = "Resolução interrompida pelo limite de segurança.";
      definirBotoesOcupados(false);
      return;
    }

    if (comAnimacao && dados.passos && dados.passos.length > 0) {
      iniciarAnimacaoPassos(dados);
    } else {
      aplicarSolucaoCompleta(dados.solucao);
      atualizarCaixaValidacao("sucesso", `${dados.nome_algoritmo}: ${dados.validacao.mensagem}`);
      el.statusTabuleiro.textContent = `Resolvido em ${dados.tempo_ms.toFixed(2)} ms com ${dados.nome_algoritmo}.`;
      definirBotoesOcupados(false);
    }
  } catch (erro) {
    el.statusTabuleiro.textContent = "Erro ao comunicar com o motor de resolução.";
    atualizarCaixaValidacao("erro", erro.message);
    definirBotoesOcupados(false);
  }
}

function iniciarAnimacaoPassos(dados) {
  // Reinicia o tabuleiro apenas com as pistas iniciais antes de animar
  estado.atual = clonarMatriz(estado.pistas);
  for (let l = 0; l < 9; l++) {
    for (let c = 0; c < 9; c++) {
      estado.origem[l][c] = estado.pistas[l][c] !== 0 ? "pista" : "vazio";
    }
  }

  estado.animando = true;
  estado.solucaoFinalPendente = dados.solucao;
  el.barraAnimacao.classList.remove("oculto");

  const passos = dados.passos;
  let indice = 0;

  function proximoPasso() {
    if (!estado.animando) return;

    if (indice >= passos.length) {
      estado.celulaAnimando = null;
      aplicarSolucaoCompleta(dados.solucao);
      el.barraAnimacao.classList.add("oculto");
      estado.animando = false;
      estado.solucaoFinalPendente = null;
      definirBotoesOcupados(false);

      const notaTruncado = dados.passos_truncados
        ? ` (exibidos os ${passos.length} primeiros eventos de ${dados.tentativas + dados.retrocessos})`
        : "";
      atualizarCaixaValidacao("sucesso", `${dados.nome_algoritmo}: ${dados.validacao.mensagem}${notaTruncado}`);
      el.statusTabuleiro.textContent = `Animação concluída · Tempo real do algoritmo: ${dados.tempo_ms.toFixed(2)} ms.`;
      return;
    }

    const passo = passos[indice];
    estado.atual[passo.l][passo.c] = passo.cor;
    estado.origem[passo.l][passo.c] = passo.cor === 0 ? "vazio" : "algoritmo";
    estado.celulaAnimando = passo;

    el.animacaoTexto.textContent =
      passo.acao === "colorir"
        ? `Colorindo vértice (${passo.l + 1}, ${passo.c + 1}) com cor ${passo.cor}`
        : `Retrocesso (backtrack) em (${passo.l + 1}, ${passo.c + 1})`;
    el.animacaoContador.textContent = `${indice + 1} / ${passos.length}`;

    renderizarTabuleiro();
    indice++;

    const atraso = Number(el.selectVelocidade.value) || 32;
    estado.timerAnimacao = setTimeout(proximoPasso, atraso);
  }

  proximoPasso();
}

function limparSolucao() {
  pararAnimacao(false);
  estado.atual = clonarMatriz(estado.pistas);
  for (let l = 0; l < 9; l++) {
    for (let c = 0; c < 9; c++) {
      estado.origem[l][c] = estado.pistas[l][c] !== 0 ? "pista" : "vazio";
    }
  }
  el.statusTabuleiro.textContent = "Solução limpa. Apenas as pistas iniciais foram mantidas.";
  atualizarCaixaValidacao("", "Tabuleiro restaurado para as pistas iniciais.");
  renderizarTabuleiro();
}

async function validarNoServidor() {
  try {
    const dados = await MotorPython.chamarJson(
      "validar",
      {
        tabuleiro: estado.atual,
        pistas_iniciais: estado.pistas,
      },
      "Erro ao validar."
    );

    if (dados.valida) {
      atualizarCaixaValidacao("sucesso", dados.mensagem);
    } else if (dados.conflitos.length > 0 || dados.pistas_alteradas.length > 0) {
      atualizarCaixaValidacao("erro", dados.mensagem);
    } else {
      atualizarCaixaValidacao("aviso", dados.mensagem);
    }
  } catch (erro) {
    atualizarCaixaValidacao("erro", erro.message);
  }
}

async function checarUnicidade() {
  el.btnUnicidade.disabled = true;
  el.textoUnicidade.textContent = "Analisando espaço de soluções do grafo...";

  try {
    const dados = await MotorPython.chamarJson(
      "unicidade",
      { tabuleiro: estado.pistas },
      "Erro ao verificar unicidade."
    );

    el.textoUnicidade.textContent =
      `${dados.mensagem} (${dados.tempo_ms.toFixed(2)} ms · ${dados.tentativas.toLocaleString("pt-BR")} tentativas)`;
  } catch (erro) {
    el.textoUnicidade.textContent = erro.message;
  } finally {
    el.btnUnicidade.disabled = false;
  }
}

async function executarComparacao() {
  el.btnComparar.disabled = true;
  el.resultadoComparacao.innerHTML =
    '<p class="estado-vazio">Executando MRV, DSATUR + Verificação Adiante e Backtracking Sequencial...</p>';

  try {
    const dados = await MotorPython.chamarJson(
      "comparar",
      { tabuleiro: estado.pistas },
      "Erro ao comparar algoritmos."
    );

    const lista = dados.resultados;
    const maiorTempo = Math.max(...lista.map((r) => r.tempo_ms), 0.01);

    el.resultadoComparacao.innerHTML = "";
    lista.forEach((item) => {
      const largura = Math.max(4, Math.round((item.tempo_ms / maiorTempo) * 100));
      const card = document.createElement("div");
      card.className = "item-comparacao";

      const statusTexto = item.resolvido
        ? `${item.tempo_ms.toFixed(2)} ms`
        : item.limite_atingido
          ? `Limite atingido (${item.tempo_ms.toFixed(1)} ms)`
          : "Não resolvido";

      card.innerHTML = `
        <div class="item-comp-topo">
          <strong>${item.nome}</strong>
          <span class="item-comp-tempo">${statusTexto}</span>
        </div>
        <p class="item-comp-desc">${item.descricao}</p>
        <div class="barra-fundo">
          <div class="barra-preenchimento ${item.resolvido ? "" : "alerta"}" style="width: ${largura}%"></div>
        </div>
        <div class="item-comp-metricas">
          <span>Tentativas: ${item.tentativas.toLocaleString("pt-BR")}</span>
          <span>Retrocessos: ${item.retrocessos.toLocaleString("pt-BR")}</span>
        </div>
      `;
      el.resultadoComparacao.appendChild(card);
    });
  } catch (erro) {
    el.resultadoComparacao.innerHTML = `<p class="estado-vazio">${erro.message}</p>`;
  } finally {
    el.btnComparar.disabled = false;
  }
}

async function exportarImagemNetworkX() {
  el.btnExportarNetworkx.disabled = true;
  const textoOriginal = el.btnExportarNetworkx.textContent;
  el.btnExportarNetworkx.textContent = "Renderizando...";

  try {
    const blob = await MotorPython.gerarImagemGrafo(
      {
        tabuleiro: estado.atual,
        pistas_iniciais: estado.pistas,
        vertice_foco: [estado.selecionada.l, estado.selecionada.c],
        modo: estado.modoGrafo,
      },
      (msg) => {
        el.btnExportarNetworkx.textContent = msg;
      }
    );

    if (estado.urlImagemNetworkx) {
      URL.revokeObjectURL(estado.urlImagemNetworkx);
    }
    estado.urlImagemNetworkx = URL.createObjectURL(blob);

    el.imgNetworkx.src = estado.urlImagemNetworkx;
    el.linkDownloadPng.href = estado.urlImagemNetworkx;
    el.linkDownloadPng.download = `grafo_sudoku_${estado.modoGrafo}.png`;
    el.previewNetworkx.classList.remove("oculto");
  } catch (erro) {
    atualizarCaixaValidacao("erro", erro.message);
  } finally {
    el.btnExportarNetworkx.disabled = false;
    el.btnExportarNetworkx.textContent = textoOriginal;
  }
}

// ==========================================================
// 5. EVENTOS DE INTERFACE, ABAS E TECLADO FÍSICO
// ==========================================================
function configurarEventos() {
  el.sliderPistas.addEventListener("input", (e) => sincronizarPistas(e.target.value));
  el.inputPistas.addEventListener("change", (e) => sincronizarPistas(e.target.value));

  document.querySelectorAll(".btn-atalho").forEach((btn) => {
    btn.addEventListener("click", () => {
      sincronizarPistas(btn.dataset.pistas);
      gerarNovoTabuleiro();
    });
  });

  el.selectAlgoritmo.addEventListener("change", (e) => {
    el.descricaoAlgoritmo.textContent = DESCRICOES_ALGORITMOS[e.target.value] || "";
  });

  el.btnGerar.addEventListener("click", gerarNovoTabuleiro);
  el.btnResolver.addEventListener("click", () => executarResolucao(false));
  el.btnAnimar.addEventListener("click", () => executarResolucao(true));
  el.btnLimpar.addEventListener("click", limparSolucao);
  el.btnPararAnimacao.addEventListener("click", () => pararAnimacao(true));
  el.btnValidar.addEventListener("click", validarNoServidor);
  el.btnUnicidade.addEventListener("click", checarUnicidade);
  el.btnComparar.addEventListener("click", executarComparacao);
  el.btnExportarNetworkx.addEventListener("click", exportarImagemNetworkX);

  el.toggleModoCores.addEventListener("change", (e) => {
    estado.modoCores = e.target.checked;
    renderizarTabuleiro();
  });

  el.btnModoVizinhanca.addEventListener("click", () => {
    estado.modoGrafo = "vizinhanca";
    el.btnModoVizinhanca.classList.add("ativo");
    el.btnModoCompleto.classList.remove("ativo");
    renderizarGrafoSVG();
  });

  el.btnModoCompleto.addEventListener("click", () => {
    estado.modoGrafo = "completo";
    el.btnModoCompleto.classList.add("ativo");
    el.btnModoVizinhanca.classList.remove("ativo");
    renderizarGrafoSVG();
  });

  // Teclado numérico clicável
  el.tecladoBotoes.querySelectorAll(".btn-num").forEach((btn) => {
    btn.addEventListener("click", () => inserirValorManual(Number(btn.dataset.valor)));
  });

  // Navegação das abas
  document.querySelectorAll(".aba").forEach((aba) => {
    aba.addEventListener("click", () => {
      const alvo = aba.dataset.aba;
      document.querySelectorAll(".aba").forEach((b) => {
        const ativa = b.dataset.aba === alvo;
        b.classList.toggle("ativa", ativa);
        b.setAttribute("aria-selected", String(ativa));
      });
      document.querySelectorAll(".conteudo-aba").forEach((painel) => {
        painel.classList.toggle("ativa", painel.id === `aba-${alvo}`);
      });
    });
  });

  // Atalhos de teclado no computador (1-9, Backspace/Delete, setas)
  document.addEventListener("keydown", (e) => {
    if (document.activeElement && ["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement.tagName)) {
      return;
    }

    if (e.key >= "1" && e.key <= "9") {
      e.preventDefault();
      inserirValorManual(Number(e.key));
    } else if (e.key === "Backspace" || e.key === "Delete" || e.key === "0") {
      e.preventDefault();
      inserirValorManual(0);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      selecionarCelula((estado.selecionada.l + 8) % 9, estado.selecionada.c);
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      selecionarCelula((estado.selecionada.l + 1) % 9, estado.selecionada.c);
    } else if (e.key === "ArrowLeft") {
      e.preventDefault();
      selecionarCelula(estado.selecionada.l, (estado.selecionada.c + 8) % 9);
    } else if (e.key === "ArrowRight") {
      e.preventDefault();
      selecionarCelula(estado.selecionada.l, (estado.selecionada.c + 1) % 9);
    }
  });
}

// ==========================================================
// 6. INICIALIZAÇÃO DA APLICAÇÃO (FASTAPI OU PYODIDE)
// ==========================================================
async function inicializarAplicacao() {
  construirGradeTabuleiro();
  configurarEventos();
  renderizarTabuleiro();

  definirBotoesOcupados(true, true);
  el.statusTabuleiro.textContent = "Conectando ao motor Python...";
  atualizarCaixaValidacao("", "Inicializando o ambiente Python...");

  try {
    const modo = await MotorPython.inicializar((mensagem) => {
      el.statusTabuleiro.textContent = mensagem;
      atualizarCaixaValidacao("", mensagem);
    });

    if (el.rodapeAlgoritmo) {
      el.rodapeAlgoritmo.textContent =
        modo === "pyodide"
          ? "Motor Python no navegador (Pyodide · WebAssembly)"
          : "Motor Python (FastAPI + NetworkX + Matplotlib)";
    }

    definirBotoesOcupados(false, true);
    await gerarNovoTabuleiro();
  } catch (erro) {
    definirBotoesOcupados(false, true);
    el.statusTabuleiro.textContent = "Não foi possível inicializar o motor Python.";
    atualizarCaixaValidacao("erro", erro.message);
  }
}

inicializarAplicacao();
