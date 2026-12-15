# -*- coding: utf-8 -*-
"""Aplicação web FastAPI para o projeto Sudoku por Coloração de Grafos."""

from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import uvicorn

from sudoku_core.algoritmos import (
    ALGORITMOS_DISPONIVEIS,
    comparar_algoritmos,
    gerar_sudoku,
    resolver_sudoku,
    verificar_unicidade,
)
from sudoku_core.grafo import (
    cores_para_matriz,
    criar_grafo_sudoku,
    matriz_para_cores,
    validar_coloracao,
    validar_parcial,
)
from sudoku_core.visualizacao import PALETA_CORES, gerar_imagem_grafo_png


# ==========================================================
# 1. CONFIGURAÇÃO DA APLICAÇÃO E GRAFO BASE
# ==========================================================
DIRETORIO_BASE = Path(__file__).resolve().parent
DIRETORIO_STATIC = DIRETORIO_BASE / "static"

# O grafo G = (V, E) do Sudoku 9x9 é fixo (81 vértices, 810 arestas)
GRAFO_SUDOKU = criar_grafo_sudoku()

app = FastAPI(
    title="Sudoku · Coloração de Grafos",
    description="Geração, resolução, análise e visualização de Sudoku modelado como coloração própria de grafos G = (V, E).",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=str(DIRETORIO_STATIC)), name="static")


# ==========================================================
# 2. MODELOS DE ENTRADA DA API
# ==========================================================
class RequisicaoGerar(BaseModel):
    qtd_pistas: int = Field(default=32, ge=17, le=81)


class RequisicaoResolver(BaseModel):
    tabuleiro: List[List[int]]
    algoritmo: str = Field(default="mrv")
    registrar_passos: bool = Field(default=False)


class RequisicaoTabuleiro(BaseModel):
    tabuleiro: List[List[int]]
    pistas_iniciais: Optional[List[List[int]]] = None


class RequisicaoImagemGrafo(BaseModel):
    tabuleiro: List[List[int]]
    pistas_iniciais: Optional[List[List[int]]] = None
    vertice_foco: Optional[List[int]] = None
    modo: str = Field(default="auto")


# ==========================================================
# 3. ROTAS DA INTERFACE E DA API
# ==========================================================
@app.get("/", include_in_schema=False)
def pagina_inicial():
    """Entrega a página principal da interface web responsiva."""
    return FileResponse(DIRETORIO_STATIC / "index.html")


@app.get("/api/info")
def obter_informacoes():
    """Retorna metadados do grafo G = (V, E), paleta de cores e algoritmos disponíveis."""
    total_arestas = sum(len(viz) for viz in GRAFO_SUDOKU.values()) // 2
    return {
        "grafo": {
            "vertices": len(GRAFO_SUDOKU),
            "arestas": total_arestas,
            "grau_por_vertice": len(GRAFO_SUDOKU[(0, 0)]),
            "numero_cores": 9,
        },
        "algoritmos": list(ALGORITMOS_DISPONIVEIS.values()),
        "paleta_cores": {str(k): v for k, v in PALETA_CORES.items()},
    }


@app.post("/api/gerar")
def api_gerar_sudoku(dados: RequisicaoGerar):
    """Gera uma matriz 9x9 válida com a quantidade de pistas escolhida (17 a 81)."""
    try:
        cores = gerar_sudoku(GRAFO_SUDOKU, dados.qtd_pistas)
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro))

    matriz = cores_para_matriz(cores)
    return {
        "qtd_pistas": dados.qtd_pistas,
        "tabuleiro": matriz,
    }


@app.post("/api/resolver")
def api_resolver_sudoku(dados: RequisicaoResolver):
    """Resolve o tabuleiro usando o algoritmo de coloração de grafos escolhido."""
    try:
        cores_iniciais = matriz_para_cores(dados.tabuleiro)
        resultado = resolver_sudoku(
            GRAFO_SUDOKU,
            cores_iniciais,
            algoritmo=dados.algoritmo,
            registrar_passos=dados.registrar_passos,
        )
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro))

    return {
        "resolvido": resultado["resolvido"],
        "algoritmo": resultado["algoritmo"],
        "nome_algoritmo": resultado["nome_algoritmo"],
        "solucao": cores_para_matriz(resultado["cores"]),
        "tempo_ms": resultado["tempo_ms"],
        "tentativas": resultado["tentativas"],
        "retrocessos": resultado["retrocessos"],
        "limite_atingido": resultado["limite_atingido"],
        "passos": resultado["passos"],
        "passos_truncados": resultado["passos_truncados"],
        "validacao": resultado["validacao"],
    }


@app.post("/api/comparar")
def api_comparar_algoritmos(dados: RequisicaoTabuleiro):
    """Compara MRV, DSATUR + Verificação Adiante e Backtracking Sequencial no mesmo tabuleiro."""
    try:
        cores_iniciais = matriz_para_cores(dados.tabuleiro)
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro))

    return {
        "resultados": comparar_algoritmos(GRAFO_SUDOKU, cores_iniciais),
    }


@app.post("/api/unicidade")
def api_verificar_unicidade(dados: RequisicaoTabuleiro):
    """Verifica se o tabuleiro atual possui solução única ou múltiplas soluções."""
    try:
        cores_iniciais = matriz_para_cores(dados.tabuleiro)
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro))

    return verificar_unicidade(GRAFO_SUDOKU, cores_iniciais)


@app.post("/api/validar")
def api_validar_tabuleiro(dados: RequisicaoTabuleiro):
    """Valida a coloração atual (completa ou parcial) verificando adjacências e pistas."""
    try:
        cores = matriz_para_cores(dados.tabuleiro)
        pistas = matriz_para_cores(dados.pistas_iniciais) if dados.pistas_iniciais else None
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro))

    validacao_completa = validar_coloracao(GRAFO_SUDOKU, cores, pistas)
    validacao_parcial = validar_parcial(GRAFO_SUDOKU, cores)
    return {
        **validacao_completa,
        "sem_conflitos": validacao_parcial["sem_conflitos"],
    }


@app.post("/api/grafo-imagem")
def api_gerar_imagem_grafo(dados: RequisicaoImagemGrafo):
    """Renderiza e devolve a imagem PNG do grafo G = (V, E) gerada com NetworkX e Matplotlib."""
    try:
        cores = matriz_para_cores(dados.tabuleiro)
        pistas = matriz_para_cores(dados.pistas_iniciais) if dados.pistas_iniciais else None
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro))

    foco = None
    if dados.vertice_foco and len(dados.vertice_foco) == 2:
        fl, fc = int(dados.vertice_foco[0]), int(dados.vertice_foco[1])
        if 0 <= fl <= 8 and 0 <= fc <= 8:
            foco = (fl, fc)

    if dados.modo not in ("auto", "completo", "vizinhanca"):
        raise HTTPException(status_code=400, detail="Modo inválido. Use 'auto', 'completo' ou 'vizinhanca'.")

    png_bytes = gerar_imagem_grafo_png(
        GRAFO_SUDOKU,
        cores,
        pistas_iniciais=pistas,
        vertice_foco=foco,
        modo=dados.modo,
    )
    return Response(content=png_bytes, media_type="image/png")


# ==========================================================
# 4. EXECUÇÃO LOCAL
# ==========================================================
if __name__ == "__main__":
    import os

    porta = int(os.environ.get("PORT", 8000))
    uvicorn.run("app:app", host="0.0.0.0", port=porta, reload=False)
