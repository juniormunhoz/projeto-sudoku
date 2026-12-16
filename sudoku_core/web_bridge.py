# -*- coding: utf-8 -*-
"""Ponte JSON para executar o núcleo Python diretamente no navegador via Pyodide."""

import base64
import json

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


# ==========================================================
# 1. GRAFO BASE DO SUDOKU G = (V, E)
# ==========================================================
GRAFO_SUDOKU = criar_grafo_sudoku()


# ==========================================================
# 2. DESPACHO DE ROTAS EM FORMATO JSON
# ==========================================================
def executar_rota_json(rota, payload_json="{}"):
    """Executa uma operação do núcleo Sudoku e devolve a resposta serializada em JSON.

    Mantém exatamente o mesmo contrato das rotas REST de app.py para que o
    frontend funcione de forma idêntica com FastAPI ou com Pyodide no navegador.
    """
    try:
        dados = json.loads(payload_json) if payload_json else {}

        if rota == "info":
            total_arestas = sum(len(viz) for viz in GRAFO_SUDOKU.values()) // 2
            resposta = {
                "grafo": {
                    "vertices": len(GRAFO_SUDOKU),
                    "arestas": total_arestas,
                    "grau_por_vertice": len(GRAFO_SUDOKU[(0, 0)]),
                    "numero_cores": 9,
                },
                "algoritmos": list(ALGORITMOS_DISPONIVEIS.values()),
            }
        elif rota == "gerar":
            qtd_pistas = int(dados.get("qtd_pistas", 32))
            cores = gerar_sudoku(GRAFO_SUDOKU, qtd_pistas)
            resposta = {
                "qtd_pistas": qtd_pistas,
                "tabuleiro": cores_para_matriz(cores),
            }
        elif rota == "resolver":
            cores_iniciais = matriz_para_cores(dados["tabuleiro"])
            algoritmo = dados.get("algoritmo", "mrv")
            registrar_passos = bool(dados.get("registrar_passos", False))
            resultado = resolver_sudoku(
                GRAFO_SUDOKU,
                cores_iniciais,
                algoritmo=algoritmo,
                registrar_passos=registrar_passos,
            )
            resposta = {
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
        elif rota == "validar":
            cores = matriz_para_cores(dados["tabuleiro"])
            pistas_raw = dados.get("pistas_iniciais")
            pistas = matriz_para_cores(pistas_raw) if pistas_raw else None
            validacao_completa = validar_coloracao(GRAFO_SUDOKU, cores, pistas)
            validacao_parcial = validar_parcial(GRAFO_SUDOKU, cores)
            resposta = {
                **validacao_completa,
                "sem_conflitos": validacao_parcial["sem_conflitos"],
            }
        elif rota == "unicidade":
            cores_iniciais = matriz_para_cores(dados["tabuleiro"])
            resposta = verificar_unicidade(GRAFO_SUDOKU, cores_iniciais)
        elif rota == "comparar":
            cores_iniciais = matriz_para_cores(dados["tabuleiro"])
            resposta = {
                "resultados": comparar_algoritmos(GRAFO_SUDOKU, cores_iniciais),
            }
        else:
            raise ValueError(f"Rota desconhecida: {rota}")

        return json.dumps({"ok": True, "dados": resposta}, ensure_ascii=False)
    except Exception as erro:
        return json.dumps({"ok": False, "erro": str(erro)}, ensure_ascii=False)


# ==========================================================
# 3. RENDERIZAÇÃO DA IMAGEM DO GRAFO (IMPORT PREGUIÇOSO)
# ==========================================================
def executar_grafo_imagem_base64(payload_json="{}"):
    """Gera o PNG do grafo via NetworkX + Matplotlib e retorna em Base64."""
    try:
        # Import local para evitar carregar NetworkX e Matplotlib antes da hora no Pyodide
        from sudoku_core.visualizacao import gerar_imagem_grafo_png

        dados = json.loads(payload_json) if payload_json else {}
        cores = matriz_para_cores(dados["tabuleiro"])
        pistas_raw = dados.get("pistas_iniciais")
        pistas = matriz_para_cores(pistas_raw) if pistas_raw else None

        foco = None
        vertice_foco = dados.get("vertice_foco")
        if isinstance(vertice_foco, list) and len(vertice_foco) == 2:
            fl, fc = int(vertice_foco[0]), int(vertice_foco[1])
            if 0 <= fl <= 8 and 0 <= fc <= 8:
                foco = (fl, fc)

        modo = dados.get("modo", "auto")
        if modo not in ("auto", "completo", "vizinhanca"):
            raise ValueError("Modo inválido. Use 'auto', 'completo' ou 'vizinhanca'.")

        png_bytes = gerar_imagem_grafo_png(
            GRAFO_SUDOKU,
            cores,
            pistas_iniciais=pistas,
            vertice_foco=foco,
            modo=modo,
        )
        imagem_base64 = base64.b64encode(png_bytes).decode("ascii")
        return json.dumps({"ok": True, "imagem_base64": imagem_base64}, ensure_ascii=False)
    except Exception as erro:
        return json.dumps({"ok": False, "erro": str(erro)}, ensure_ascii=False)
