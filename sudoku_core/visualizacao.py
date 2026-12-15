# -*- coding: utf-8 -*-
"""Visualização do grafo do Sudoku G = (V, E) usando NetworkX e Matplotlib."""

import io

import matplotlib
matplotlib.use("Agg")
import networkx as nx
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from sudoku_core.grafo import obter_arestas, obter_vizinhos_por_tipo

# ==========================================================
# 1. PALETA DAS 9 CORES DO GRAFO
# ==========================================================
PALETA_CORES = {
    0: "#EFECE4",  # Vértice ainda sem cor
    1: "#D94F3D",  # Cor 1 - Terracota
    2: "#D97E26",  # Cor 2 - Âmbar
    3: "#C29B1E",  # Cor 3 - Ocre
    4: "#2F855A",  # Cor 4 - Esmeralda
    5: "#1D8287",  # Cor 5 - Petróleo
    6: "#2B6CB0",  # Cor 6 - Cobalto
    7: "#4E59C9",  # Cor 7 - Índigo
    8: "#A63A76",  # Cor 8 - Vinho
    9: "#7A5230",  # Cor 9 - Sépia
}

COR_FUNDO = "#FAF8F4"
COR_TINTA = "#1A1D23"
COR_BORDA_BLOCO = "#DDD7C9"


# ==========================================================
# 2. CONSTRUÇÃO DO GRAFO NETWORKX E POSICIONAMENTO
# ==========================================================
def construir_grafo_networkx(grafo):
    """Converte a lista de adjacência do Sudoku para um objeto nx.Graph."""
    G = nx.Graph()
    for vertice in sorted(grafo.keys()):
        G.add_node(vertice)

    for u, v in obter_arestas(grafo):
        G.add_edge(u, v)

    return G


def _posicoes_grade_blocos():
    """Calcula coordenadas (x, y) dos 81 vértices com leve separação entre blocos 3x3."""
    posicoes = {}
    espaco_bloco = 0.42

    for l in range(9):
        for c in range(9):
            x = c + (c // 3) * espaco_bloco
            y = -(l + (l // 3) * espaco_bloco)
            posicoes[(l, c)] = (x, y)

    return posicoes


def _desenhar_curva(ax, p1, p2, cor, largura, alpha, rad=0.18, zorder=2):
    """Desenha uma aresta suavemente curvada para manter a leitura limpa."""
    aresta = FancyArrowPatch(
        p1,
        p2,
        connectionstyle=f"arc3,rad={rad}",
        arrowstyle="-",
        color=cor,
        linewidth=largura,
        alpha=alpha,
        zorder=zorder,
    )
    ax.add_patch(aresta)


# ==========================================================
# 3. RENDERIZAÇÃO DA IMAGEM DO GRAFO (PNG EM ALTA RESOLUÇÃO)
# ==========================================================
def gerar_imagem_grafo_png(grafo, cores, pistas_iniciais=None, vertice_foco=None, modo="auto"):
    """Gera uma imagem PNG do grafo G = (V, E) usando NetworkX e Matplotlib.

    Parâmetros:
      - grafo: lista de adjacência com os 81 vértices;
      - cores: dicionário {(l, c): 0..9} com o estado atual do tabuleiro;
      - pistas_iniciais: dicionário opcional {(l, c): 0..9} para distinguir pistas fixas;
      - vertice_foco: tupla (l, c) opcional para destacar seus 20 vizinhos;
      - modo: 'completo', 'vizinhanca' ou 'auto'.
    """
    G = construir_grafo_networkx(grafo)
    pos = _posicoes_grade_blocos()

    if modo == "auto":
        modo_ativo = "vizinhanca" if vertice_foco is not None else "completo"
    else:
        modo_ativo = modo

    if modo_ativo == "vizinhanca" and vertice_foco is None:
        vertice_foco = (4, 4)  # Centro do tabuleiro como padrão didático

    fig = Figure(figsize=(10.5, 11.4), dpi=170, facecolor=COR_FUNDO)
    canvas = FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    ax.set_facecolor(COR_FUNDO)

    # Molduras sutis marcando os 9 blocos 3x3
    espaco_bloco = 0.42
    for bl in range(3):
        for bc in range(3):
            x0 = bc * (3 + espaco_bloco) - 0.44
            y0 = -(bl * (3 + espaco_bloco) + 2) - 0.44
            caixa = FancyBboxPatch(
                (x0, y0),
                2.88,
                2.88,
                boxstyle="round,pad=0.06,rounding_size=0.16",
                facecolor="#FFFFFF",
                edgecolor=COR_BORDA_BLOCO,
                linewidth=1.1,
                zorder=0,
            )
            ax.add_patch(caixa)

    # Desenho das arestas conforme o modo escolhido
    vizinhos_foco = set()
    if modo_ativo == "vizinhanca":
        grupos = obter_vizinhos_por_tipo(vertice_foco)
        vizinhos_foco = set(grupos["linha"]) | set(grupos["coluna"]) | set(grupos["bloco"])

        # Arestas de fundo muito sutis para dar contexto estrutural
        nx.draw_networkx_edges(
            G,
            pos,
            ax=ax,
            edge_color="#D8D2C5",
            width=0.35,
            alpha=0.22,
        )

        # Destaca as 20 arestas incidentes ao vértice em foco, separadas por restrição
        p_foco = pos[vertice_foco]
        for v in grupos["linha"]:
            rad = 0.24 if v[1] > vertice_foco[1] else -0.24
            _desenhar_curva(ax, p_foco, pos[v], "#D94F3D", largura=1.8, alpha=0.82, rad=rad, zorder=2)

        for v in grupos["coluna"]:
            rad = 0.24 if v[0] > vertice_foco[0] else -0.24
            _desenhar_curva(ax, p_foco, pos[v], "#2B6CB0", largura=1.8, alpha=0.82, rad=rad, zorder=2)

        for v in grupos["bloco"]:
            _desenhar_curva(ax, p_foco, pos[v], "#2F855A", largura=2.0, alpha=0.88, rad=0.10, zorder=2)
    else:
        # Modo completo: desenha todas as 810 arestas de forma organizada e legível
        for u, v in G.edges():
            p1, p2 = pos[u], pos[v]
            if u[0] == v[0]:  # Mesma linha
                dist = abs(u[1] - v[1])
                rad = 0.0 if dist == 1 else (0.14 if dist <= 4 else 0.22)
                _desenhar_curva(ax, p1, p2, "#C86A5B", largura=0.45, alpha=0.24, rad=rad, zorder=1)
            elif u[1] == v[1]:  # Mesma coluna
                dist = abs(u[0] - v[0])
                rad = 0.0 if dist == 1 else (0.14 if dist <= 4 else 0.22)
                _desenhar_curva(ax, p1, p2, "#5B84B1", largura=0.45, alpha=0.24, rad=rad, zorder=1)
            else:  # Mesmo bloco 3x3 (diagonais internas)
                _desenhar_curva(ax, p1, p2, "#4C9A70", largura=0.55, alpha=0.30, rad=0.0, zorder=1)

    # Desenho dos 81 vértices com distinção visual entre pista inicial e solução
    for vertice in G.nodes():
        cor_num = cores[vertice]
        eh_pista = pistas_iniciais is not None and pistas_iniciais[vertice] != 0
        cor_preenchimento = PALETA_CORES[cor_num]

        if modo_ativo == "vizinhanca":
            em_destaque = (vertice == vertice_foco) or (vertice in vizinhos_foco)
            alpha_no = 1.0 if em_destaque else 0.30
        else:
            alpha_no = 1.0

        # Borda mais grossa e escura para pistas iniciais; anel escuro para o foco
        if modo_ativo == "vizinhanca" and vertice == vertice_foco:
            cor_borda = "#111318"
            largura_borda = 3.2
            tamanho_no = 620
        elif eh_pista:
            cor_borda = "#1A1D23"
            largura_borda = 2.4
            tamanho_no = 500
        else:
            cor_borda = "#FFFFFF" if cor_num != 0 else "#C9C2B3"
            largura_borda = 1.5
            tamanho_no = 470

        colecao_no = nx.draw_networkx_nodes(
            G,
            pos,
            nodelist=[vertice],
            ax=ax,
            node_color=[cor_preenchimento],
            edgecolors=cor_borda,
            linewidths=largura_borda,
            node_size=tamanho_no,
            alpha=alpha_no,
        )
        colecao_no.set_zorder(5)

        # Rótulo numérico dentro do vértice
        rotulo = str(cor_num) if cor_num != 0 else ""
        if rotulo:
            cor_texto = "#FFFFFF" if cor_num != 0 else "#6E6A61"
            ax.text(
                pos[vertice][0],
                pos[vertice][1],
                rotulo,
                ha="center",
                va="center",
                fontsize=11 if eh_pista else 10.5,
                fontweight="bold" if eh_pista else "normal",
                color=cor_texto,
                alpha=alpha_no,
                zorder=6,
            )

    # Coordenadas das linhas (L1..L9) e colunas (C1..C9) nas margens
    for i in range(9):
        coord_x = i + (i // 3) * espaco_bloco
        coord_y = -(i + (i // 3) * espaco_bloco)
        ax.text(coord_x, 0.72, f"C{i + 1}", ha="center", va="center", fontsize=8.5, color="#6A665E", fontweight="bold")
        ax.text(-0.76, coord_y, f"L{i + 1}", ha="center", va="center", fontsize=8.5, color="#6A665E", fontweight="bold")

    # Título e subtítulo informativo com espaçamento limpo
    total_coloridos = sum(1 for v in cores.values() if v != 0)
    total_pistas = sum(1 for v in pistas_iniciais.values() if v != 0) if pistas_iniciais else 0

    if modo_ativo == "vizinhanca":
        fl, fc = vertice_foco
        titulo = f"Grafo do Sudoku G = (V, E) — Vizinhança do Vértice ({fl + 1}, {fc + 1})"
        subtitulo = (
            f"|V| = {G.number_of_nodes()} vértices · |E| = {G.number_of_edges()} arestas · "
            f"grau d(v) = {G.degree(vertice_foco)} (8 linha + 8 coluna + 4 bloco) · "
            f"{total_pistas} pistas / {total_coloridos} coloridos"
        )
    else:
        titulo = "Grafo do Sudoku G = (V, E) — Coloração Própria com 9 Cores"
        subtitulo = (
            f"|V| = {G.number_of_nodes()} vértices · |E| = {G.number_of_edges()} arestas · "
            f"grau regular Δ = 20 · {total_pistas} pistas iniciais · {total_coloridos}/81 coloridos"
        )

    fig.suptitle(titulo, fontsize=14, fontweight="bold", color=COR_TINTA, y=0.955)
    fig.text(0.5, 0.922, subtitulo, ha="center", va="center", fontsize=9.5, color="#5A5750")

    # Legenda inferior das 9 cores + distinção pista/solução + tipos de aresta
    itens_cores = [
        Line2D(
            [0], [0],
            marker="o",
            color="none",
            label=f"Cor {num}",
            markerfacecolor=PALETA_CORES[num],
            markeredgecolor="#FFFFFF",
            markersize=9,
        )
        for num in range(1, 10)
    ]

    legenda_cores = ax.legend(
        handles=itens_cores,
        loc="lower center",
        bbox_to_anchor=(0.5, -0.075),
        ncol=9,
        frameon=False,
        fontsize=8.3,
        handletextpad=0.25,
        columnspacing=0.9,
    )
    ax.add_artist(legenda_cores)

    itens_estrutura = [
        Line2D([0], [0], marker="o", color="none", label="Pista inicial (borda escura)",
               markerfacecolor="#7A766E", markeredgecolor="#1A1D23", markeredgewidth=2.2, markersize=8.5),
        Line2D([0], [0], marker="o", color="none", label="Colorido pelo algoritmo",
               markerfacecolor="#2B6CB0", markeredgecolor="#FFFFFF", markeredgewidth=1.4, markersize=8.5),
        Line2D([0], [0], color="#D94F3D", lw=2, label="Aresta de linha"),
        Line2D([0], [0], color="#2B6CB0", lw=2, label="Aresta de coluna"),
        Line2D([0], [0], color="#2F855A", lw=2, label="Aresta de bloco 3×3"),
    ]
    ax.legend(
        handles=itens_estrutura,
        loc="lower center",
        bbox_to_anchor=(0.5, -0.125),
        ncol=3,
        frameon=False,
        fontsize=8.3,
        columnspacing=1.2,
    )

    ax.set_xlim(-1.15, 9.45)
    ax.set_ylim(-9.45, 1.15)
    ax.set_aspect("equal")
    ax.axis("off")

    fig.subplots_adjust(left=0.04, right=0.96, top=0.89, bottom=0.14)

    buffer = io.BytesIO()
    canvas.print_png(buffer)
    return buffer.getvalue()
