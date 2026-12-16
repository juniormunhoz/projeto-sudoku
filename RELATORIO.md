# Relatório — Atividade 4: Resolução de Sudoku por Coloração de Grafos

## 1. Introdução

O Sudoku clássico em grade $9 \times 9$ consiste em atribuir números de $1$ a $9$ a todas as células vazias de modo que não haja repetição de valores em nenhuma linha, em nenhuma coluna e em nenhum dos nove blocos $3 \times 3$. Embora seja popularmente conhecido como um passatempo lógico, o Sudoku possui uma formulação direta e elegante na **Teoria dos Grafos**: resolver o tabuleiro equivale exatamente a encontrar uma **coloração própria de vértices** usando nove cores, respeitando as cores fixas correspondentes às pistas iniciais.

Este projeto implementa essa modelagem integralmente em Python, associando um núcleo matemático limpo (`sudoku_core/`) a uma interface gráfica web responsiva (HTML/CSS/JavaScript) acessível tanto pelo computador quanto pelo celular. A arquitetura funciona de modo híbrido: publicada gratuitamente no **GitHub Pages**, executa o próprio código Python de `sudoku_core/` diretamente no navegador via **Pyodide (WebAssembly)** — incluindo a geração de imagens com **NetworkX** e **Matplotlib** — e também pode ser executada localmente via servidor **FastAPI** (`app.py`).

---

## 2. Representação do Sudoku por meio da Teoria dos Grafos

O tabuleiro $9 \times 9$ é modelado como um grafo simples e não-direcionado $G = (V, E)$, construído na função `criar_grafo_sudoku()` em [`sudoku_core/grafo.py`](sudoku_core/grafo.py):

- **Conjunto de vértices ($V$):** cada célula do tabuleiro na linha $l \in \{0, \dots, 8\}$ e coluna $c \in \{0, \dots, 8\}$ é representada por um vértice $(l, c)$, totalizando:
  $$|V| = 9 \times 9 = 81 \text{ vértices}$$

- **Conjunto de arestas ($E$):** existe uma aresta ligando dois vértices distintos $u = (l_1, c_1)$ e $v = (l_2, c_2)$ se, e somente se, eles compartilham ao menos uma restrição do Sudoku:
  1. Mesma linha: $l_1 = l_2$ (8 vizinhos por vértice);
  2. Mesma coluna: $c_1 = c_2$ (8 vizinhos por vértice);
  3. Mesmo bloco $3 \times 3$: $\lfloor l_1 / 3 \rfloor = \lfloor l_2 / 3 \rfloor$ e $\lfloor c_1 / 3 \rfloor = \lfloor c_2 / 3 \rfloor$ (4 vizinhos exclusivos adicionais, pois os outros 4 do bloco já pertencem à mesma linha ou à mesma coluna).

  Portanto, $G$ é um **grafo 20-regular**, no qual todo vértice tem grau $d(v) = 8 + 8 + 4 = 20$. Pelo Lema do Aperto de Mãos:
  $$|E| = \frac{1}{2} \sum_{v \in V} d(v) = \frac{81 \times 20}{2} = 810 \text{ arestas}$$

- **Cores e pré-coloração:** os números de $1$ a $9$ correspondem às $9$ cores disponíveis ($C = \{1, 2, \dots, 9\}$). As células vazias recebem valor `0` (vértice ainda sem cor). As pistas iniciais (entre $17$ e $81$, conforme demonstrado pela pesquisa de 2012 citada na atividade) representam **vértices pré-coloridos** cujas cores permanecem imutáveis durante a resolução.

- **Cores disponíveis por Teoria dos Conjuntos:** para qualquer vértice $v \in V$, o conjunto de cores legalmente disponíveis em um dado instante é dado diretamente pela diferença de conjuntos (`cores_disponiveis()`):
  $$\text{Livres}(v) = \{1, 2, 3, 4, 5, 6, 7, 8, 9\} \setminus \{\text{cor}(u) \mid u \in N(v),\ \text{cor}(u) \neq 0\}$$

### Visualização do Grafo Gerada com NetworkX e Matplotlib

A imagem abaixo ilustra a vizinhança do vértice central $(5, 5)$ no exemplo clássico do enunciado, evidenciando suas $20$ arestas incidentes (linha em vermelho, coluna em azul e bloco $3 \times 3$ em verde) e a distinção visual entre pistas iniciais (borda escura reforçada) e vértices coloridos pelo algoritmo:

![Vizinhança do vértice (5, 5) no grafo do Sudoku](docs/grafo_vizinhanca.png)

A visão global completa do grafo $G = (V, E)$ com todos os $81$ vértices coloridos e as $810$ arestas conectando linhas, colunas e blocos $3 \times 3$:

![Grafo completo do Sudoku G = (V, E) colorido com 9 cores](docs/grafo_completo.png)

---

## 3. Geração de Tabuleiros Válidos

Para garantir que todo tabuleiro gerado com $N \in [17, 81]$ pistas possua **pelo menos uma solução válida**, a função `gerar_sudoku()` em [`sudoku_core/algoritmos.py`](sudoku_core/algoritmos.py) adota uma estratégia construtiva em duas etapas:

1. Parte de um grafo completamente vazio ($81$ vértices com valor `0`) e gera uma coloração própria completa e aleatória aplicando busca com retrocesso e ordenação aleatória das cores candidatas (`_preencher_aleatorio()`).
2. Sorteia uniformemente $(81 - N)$ vértices via `random.sample` e remove suas cores (definindo-as como `0`), convertendo o resultado para a matriz $9 \times 9$.

Como a remoção de cores de uma coloração completa válida nunca destrói a solução original, o tabuleiro gerado respeita todas as regras do Sudoku e tem solução matematicamente garantida. Adicionalmente, a aplicação oferece o módulo `verificar_unicidade()`, que busca até **2 soluções distintas** usando MRV para informar ao usuário se o conjunto de pistas admite **solução única** ou **múltiplas soluções**.

---

## 4. Algoritmos de Coloração Utilizados

Para resolver o problema — e permitir comparar empiricamente o impacto das heurísticas de Teoria dos Grafos — foram implementados **três algoritmos de coloração** em [`sudoku_core/algoritmos.py`](sudoku_core/algoritmos.py):

### 4.1. Backtracking + MRV (Vértice Mais Restrito) — Estratégia Principal
Baseada diretamente na modelagem original do protótipo (`teste_grafo_sudoku.py`), a heurística **MRV (*Minimum Remaining Values*)** seleciona, a cada passo recursivo, o vértice não colorido com a **menor quantidade de cores livres** ($|\text{Livres}(v)|$).
- Se algum vértice possuir $0$ cores livres, o ramo é podado imediatamente (beco sem saída).
- Se algum vértice possuir apenas $1$ cor livre, ele é escolhido na hora (escolha forçada), propagando deduções lógicas antes de qualquer ramificação.
- Caso uma escolha leve a um impasse futuro, o algoritmo desfaz a atribuição (`cores[v] = 0`), contabilizando um **retrocesso (*backtrack*)**, e tenta a próxima cor disponível.

### 4.2. DSATUR + Verificação Adiante (*Forward Checking*) + LCV
Inspirado no algoritmo clássico de coloração de grafos **DSATUR** (Brélaz, 1979):
- Escolhe o vértice não colorido com o **maior grau de saturação** (maior número de cores distintas presentes em sua vizinhança, equivalente a $9 - |\text{domínio}(v)|$), desempatando pelo **maior grau dinâmico** (maior quantidade de vizinhos ainda sem cor).
- Ordena as cores candidatas pela heurística **LCV (*Least Constraining Value*)**, testando primeiro as cores que eliminam menos opções dos vizinhos ainda livres.
- Aplica **Verificação Adiante (*Forward Checking*)**: ao pintar um vértice com a cor $c$, remove $c$ do domínio de todos os seus vizinhos livres e já interrompe o ramo antes mesmo da próxima chamada recursiva caso algum vizinho fique com domínio vazio.

### 4.3. Backtracking Sequencial (Sem Heurística)
Percorre os vértices vazios na ordem fixa da matriz, linha por linha de $(0, 0)$ até $(8, 8)$, atribuindo a primeira cor livre e retrocedendo quando necessário. Serve como linha de base (*baseline*) na aba **Comparar** da interface, deixando visível o enorme ganho de desempenho trazido pelas heurísticas MRV e DSATUR na redução de tentativas e retrocessos.

---

## 5. Validação da Solução

A validação formal da coloração encontrada — tanto para a resolução automática quanto para o preenchimento manual feito pelo usuário — é realizada pela função `validar_coloracao()` em [`sudoku_core/grafo.py`](sudoku_core/grafo.py), que audita rigorosamente três condições matemáticas:

1. **Completude:** todos os $81$ vértices do grafo devem possuir uma cor pertencente ao conjunto $\{1, 2, \dots, 9\}$ (nenhuma célula restante com valor `0`).
2. **Coloração própria (ausência de conflitos de adjacência):** para todo vértice $u \in V$ e todo vizinho $v \in N(u)$ (verificando todas as $810$ arestas de linha, coluna e bloco $3 \times 3$), exige-se $\text{cor}(u) \neq \text{cor}(v)$.
3. **Preservação das pistas iniciais:** para todo vértice $v$ que possuía pista inicial $\text{pista}(v) \neq 0$, verifica-se que $\text{cor}(v) = \text{pista}(v)$.

Além da validação em tempo de execução pela interface e pela API (`/api/validar`), o projeto conta com uma suíte de testes automatizados em [`tests/test_sudoku.py`](tests/test_sudoku.py) validando a topologia do grafo, os limites de $17$ a $81$ pistas, os três algoritmos de coloração, a detecção de conflitos e pistas alteradas, a verificação de unicidade e a renderização das imagens com NetworkX e Matplotlib.
