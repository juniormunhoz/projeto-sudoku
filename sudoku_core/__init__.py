# -*- coding: utf-8 -*-
"""Pacote principal da modelagem e resolução de Sudoku por Coloração de Grafos."""

from sudoku_core.grafo import (
    TODAS_CORES,
    criar_grafo_sudoku,
    cores_disponiveis,
    cores_para_matriz,
    matriz_para_cores,
    obter_arestas,
    obter_vizinhos_por_tipo,
    validar_coloracao,
    validar_parcial,
)
from sudoku_core.algoritmos import (
    ALGORITMOS_DISPONIVEIS,
    comparar_algoritmos,
    gerar_sudoku,
    resolver_sudoku,
    verificar_unicidade,
)
