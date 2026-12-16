# Sudoku por Coloração de Grafos — $G = (V, E)$

Projeto desenvolvido em Python para a **Atividade 4: Sudoku** (Teoria dos Grafos), modelando o tabuleiro $9 \times 9$ como um grafo simples de **81 vértices**, **810 arestas** e **grau regular 20**, resolvido por algoritmos de **coloração própria com 9 cores**.

> O relatório técnico exigido pela atividade está disponível em **[`RELATORIO.md`](RELATORIO.md)**.

---

## Como Publicar Gratuitamente no GitHub Pages (Sem Cartão de Crédito)

Este projeto funciona de forma **híbrida**:
- **No GitHub Pages (online, 100% gratuito, sem servidor e sem cartão):** o navegador carrega o interpretador Python oficial via **Pyodide (WebAssembly)** e executa diretamente os módulos de [`sudoku_core/`](sudoku_core/), incluindo **NetworkX** e **Matplotlib** para gerar a imagem do grafo.
- **Localmente no seu PC:** continua funcionando com o servidor **FastAPI** (`python3 app.py`).

### Ativando o GitHub Pages em 3 cliques
1. Acesse o repositório no GitHub: **`https://github.com/juniormunhoz/projeto-sudoku`**
2. Vá em **Settings → Pages**
3. Em **Build and deployment → Source**, selecione **Deploy from a branch**, escolha a branch **`main`** e a pasta **`/ (root)`**, e clique em **Save**.

Em cerca de 1 minuto, o link público ficará acessível tanto pelo computador quanto pelo celular em:
`https://juniormunhoz.github.io/projeto-sudoku/`

---

## Funcionalidades Implementadas

### Requisitos obrigatórios
- Escolha da quantidade de pistas iniciais entre **17 e 81** (com controle deslizante, campo numérico e atalhos rápidos).
- Geração aleatória de tabuleiros $9 \times 9$ válidos (células vazias representadas por `0`) com garantia matemática de solução.
- Resolução automática por **coloração de grafos** preservando integralmente as pistas iniciais.
- **Distinção visual clara** entre pistas iniciais, números encontrados pelo algoritmo, jogadas manuais e conflitos — além do alternador **Cores do grafo** (9 cores aplicadas diretamente nas células).
- Exibição precisa do **tempo de execução (ms)** medido com `time.perf_counter()`.
- Interface web **responsiva**, funcional tanto no **computador** quanto no **celular**.

### Funcionalidades adicionais
- **Visualização passo a passo (animação)** do processo de coloração e retrocesso (*backtracking*), com controle de velocidade.
- **Representação gráfica interativa dos vértices e arestas** (SVG clicável com modo *Vizinhança de 20 arestas* e *Grafo completo de 810 arestas*).
- **Exportação de imagem em alta resolução (PNG)** gerada em Python com **NetworkX + Matplotlib** (tanto localmente via FastAPI quanto direto no navegador via Pyodide).
- **Contagem de tentativas e retrocessos** realizados pelo algoritmo.
- **Verificação da unicidade da solução** (detecta se o tabuleiro tem solução única ou múltiplas soluções).
- **Modo manual completo** com teclado numérico integrado (toque no celular e teclado físico no PC) e detecção de conflitos em tempo real.
- **Comparação entre três heurísticas de coloração** no mesmo tabuleiro:
  1. **Backtracking + MRV** (vértice mais restrito)
  2. **DSATUR + Verificação Adiante + LCV**
  3. **Backtracking Sequencial** (ordem fixa sem heurística)

---

## Visualização do Grafo (NetworkX + Matplotlib)

![Grafo do Sudoku - Vizinhança](docs/grafo_vizinhanca.png)

---

## Estrutura do Projeto

```text
projeto-sudoku/
├── index.html                 # Interface web responsiva na raiz (GitHub Pages e FastAPI)
├── .nojekyll                  # Garante que o GitHub Pages sirva arquivos com '_' (__init__.py)
├── app.py                     # Servidor web FastAPI opcional para execução local
├── sudoku_core/
│   ├── __init__.py
│   ├── grafo.py               # Modelagem G = (V, E), matriz 9x9 e validação
│   ├── algoritmos.py          # Gerador, MRV, DSATUR+FC, Sequencial e unicidade
│   ├── visualizacao.py        # Renderização do grafo em PNG (NetworkX + Matplotlib)
│   └── web_bridge.py          # Ponte JSON/Base64 para rodar sudoku_core no Pyodide
├── static/
│   ├── style.css              # Design editorial claro e responsivo
│   ├── motor_python.js        # Motor híbrido (detecta FastAPI local ou Pyodide no navegador)
│   └── app.js                 # Interatividade, modo manual, animação e grafo SVG
├── tests/
│   └── test_sudoku.py         # Testes automatizados do núcleo, visualização e ponte web
├── docs/
│   ├── grafo_vizinhanca.png   # Exemplo de vizinhança gerado via NetworkX
│   └── grafo_completo.png     # Exemplo do grafo completo (810 arestas)
├── teste_grafo_sudoku.py      # Protótipo original mantido intacto
├── RELATORIO.md               # Relatório explicativo da atividade
├── requirements.txt           # Dependências Python para execução local
└── render.yaml                # Manifesto opcional para deploy no Render (plano free)
```

---

## Como Executar Localmente (Opcional)

1. **Instale as dependências:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Inicie a aplicação:**
   ```bash
   python3 app.py
   ```
   *(ou `uvicorn app:app --reload`)*

3. **Acesse no navegador:**
   - Computador: `http://localhost:8000`
   - Celular na mesma rede Wi-Fi: `http://<IP-DO-SEU-PC>:8000`

4. **Executar os testes automatizados:**
   ```bash
   python3 -m unittest discover -s tests -v
   ```
