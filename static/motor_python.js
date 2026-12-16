/* ==========================================================
   MOTOR PYTHON HÍBRIDO — FASTAPI LOCAL OU PYODIDE (GITHUB PAGES)
   ========================================================== */

const MotorPython = (() => {
  const PYODIDE_INDEX_URL = "https://cdn.jsdelivr.net/pyodide/v0.29.5/full/";
  const PYODIDE_SCRIPT_URL = `${PYODIDE_INDEX_URL}pyodide.js`;
  const ARQUIVOS_CORE = [
    "__init__.py",
    "grafo.py",
    "algoritmos.py",
    "visualizacao.py",
    "web_bridge.py",
  ];

  let modoAtivo = null; // "api" | "pyodide"
  let pyodide = null;
  let fnRotaJson = null;
  let fnImagemBase64 = null;
  let pacotesGraficosCarregados = false;
  let promessaInicializacao = null;

  function aguardarFrame() {
    return new Promise((resolve) => {
      requestAnimationFrame(() => setTimeout(resolve, 0));
    });
  }

  async function lerRespostaJson(resp, mensagemPadrao) {
    const tipo = resp.headers.get("content-type") || "";
    if (tipo.includes("application/json")) {
      const dados = await resp.json();
      if (!resp.ok) throw new Error(dados.detail || mensagemPadrao);
      return dados;
    }
    const texto = await resp.text();
    if (!resp.ok) {
      throw new Error(`${mensagemPadrao} (HTTP ${resp.status}${texto ? `: ${texto.slice(0, 80)}` : ""})`);
    }
    return JSON.parse(texto);
  }

  async function detectarBackendApi() {
    const host = window.location.hostname || "";
    const protocolo = window.location.protocol || "";
    const params = new URLSearchParams(window.location.search);

    if (host.endsWith("github.io") || protocolo === "file:" || params.get("modo") === "pyodide") {
      return false;
    }

    const controlador = new AbortController();
    const tempoLimite = setTimeout(() => controlador.abort(), 2500);

    try {
      const resp = await fetch("./api/info", {
        method: "GET",
        signal: controlador.signal,
        cache: "no-store",
      });
      const tipo = resp.headers.get("content-type") || "";
      if (!resp.ok || !tipo.includes("application/json")) {
        return false;
      }
      const dados = await resp.json();
      return Boolean(dados && dados.grafo && dados.grafo.vertices === 81);
    } catch (_) {
      return false;
    } finally {
      clearTimeout(tempoLimite);
    }
  }

  function carregarScriptPyodide() {
    if (typeof window.loadPyodide === "function") {
      return Promise.resolve();
    }

    return new Promise((resolve, reject) => {
      const existente = document.querySelector(`script[src="${PYODIDE_SCRIPT_URL}"]`);
      if (existente) {
        existente.addEventListener("load", () => resolve(), { once: true });
        existente.addEventListener("error", () => reject(new Error("Falha ao carregar script do Pyodide.")), { once: true });
        return;
      }

      const script = document.createElement("script");
      script.src = PYODIDE_SCRIPT_URL;
      script.async = true;
      script.onload = () => resolve();
      script.onerror = () => reject(new Error("Não foi possível carregar o Pyodide a partir do CDN jsDelivr."));
      document.head.appendChild(script);
    });
  }

  async function inicializarPyodide(aoAtualizarStatus) {
    aoAtualizarStatus?.("Carregando interpretador Python no navegador (Pyodide)...");
    await aguardarFrame();
    await carregarScriptPyodide();

    pyodide = await window.loadPyodide({ indexURL: PYODIDE_INDEX_URL });

    aoAtualizarStatus?.("Carregando módulos Python (sudoku_core)...");
    await aguardarFrame();

    const arquivosLidos = await Promise.all(
      ARQUIVOS_CORE.map(async (nome) => {
        const resp = await fetch(`./sudoku_core/${nome}`, { cache: "no-store" });
        if (!resp.ok) {
          throw new Error(`Não foi possível carregar ./sudoku_core/${nome} (HTTP ${resp.status}).`);
        }
        return { nome, codigo: await resp.text() };
      })
    );

    pyodide.FS.mkdirTree("/app/sudoku_core");
    arquivosLidos.forEach(({ nome, codigo }) => {
      pyodide.FS.writeFile(`/app/sudoku_core/${nome}`, codigo, { encoding: "utf8" });
    });

    pyodide.runPython(`
import sys
if "/app" not in sys.path:
    sys.path.insert(0, "/app")
from sudoku_core.web_bridge import executar_rota_json, executar_grafo_imagem_base64
`);

    fnRotaJson = pyodide.globals.get("executar_rota_json");
    fnImagemBase64 = pyodide.globals.get("executar_grafo_imagem_base64");
  }

  async function inicializar(aoAtualizarStatus) {
    if (modoAtivo) return modoAtivo;
    if (promessaInicializacao) return promessaInicializacao;

    promessaInicializacao = (async () => {
      const temApi = await detectarBackendApi();
      if (temApi) {
        modoAtivo = "api";
        return modoAtivo;
      }

      await inicializarPyodide(aoAtualizarStatus);
      modoAtivo = "pyodide";
      return modoAtivo;
    })();

    try {
      return await promessaInicializacao;
    } catch (erro) {
      promessaInicializacao = null;
      throw erro;
    }
  }

  function obterModo() {
    return modoAtivo;
  }

  async function chamarJson(rota, payload = {}, mensagemPadrao = "Erro ao executar operação.") {
    if (!modoAtivo) {
      await inicializar();
    }

    if (modoAtivo === "api") {
      const resp = await fetch(`./api/${rota}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      return lerRespostaJson(resp, mensagemPadrao);
    }

    await aguardarFrame();
    const respostaBruta = fnRotaJson(rota, JSON.stringify(payload));
    const resultado = JSON.parse(respostaBruta);
    if (!resultado.ok) {
      throw new Error(resultado.erro || mensagemPadrao);
    }
    return resultado.dados;
  }

  async function gerarImagemGrafo(payload = {}, aoAtualizarStatus) {
    if (!modoAtivo) {
      await inicializar(aoAtualizarStatus);
    }

    if (modoAtivo === "api") {
      const resp = await fetch("./api/grafo-imagem", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!resp.ok) {
        throw new Error(`Não foi possível gerar a imagem do grafo (HTTP ${resp.status}).`);
      }
      return resp.blob();
    }

    if (!pacotesGraficosCarregados) {
      aoAtualizarStatus?.("Carregando NetworkX e Matplotlib...");
      await aguardarFrame();
      await pyodide.loadPackage(["networkx", "matplotlib"]);
      pacotesGraficosCarregados = true;
    }

    aoAtualizarStatus?.("Renderizando PNG...");
    await aguardarFrame();

    const respostaBruta = fnImagemBase64(JSON.stringify(payload));
    const resultado = JSON.parse(respostaBruta);
    if (!resultado.ok) {
      throw new Error(resultado.erro || "Não foi possível gerar a imagem do grafo.");
    }

    const binario = atob(resultado.imagem_base64);
    const bytes = new Uint8Array(binario.length);
    for (let i = 0; i < binario.length; i++) {
      bytes[i] = binario.charCodeAt(i);
    }
    return new Blob([bytes], { type: "image/png" });
  }

  return {
    inicializar,
    obterModo,
    chamarJson,
    gerarImagemGrafo,
  };
})();

window.MotorPython = MotorPython;
