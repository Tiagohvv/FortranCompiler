# Compilador Simple Fortran

Este projeto é um compilador para uma linguagem derivada de Fortran, implementado em Python usando PLY (Python Lex-Yacc).

## Estrutura do Projeto

O projeto está organizado em três componentes principais:

1.  **Lexer (`lexer.py`)**:
    *   Responsável por analisar lexicalmente o código-fonte.
    *   Tokeniza palavras-chave, operadores, identificadores, literais numéricos e strings.
    *   Lida com comentários e espaços em branco.

2.  **Yacc (`yaccer.py`)**:
    *   Responsável pela análise sintática do código-fonte.
    *   Constrói uma Abstract Syntax Tree (AST) que representa a estrutura do programa.
    *   Define a gramática da linguagem, incluindo estruturas de controlo e declarações.

3.  **AST (`astree.py`)**:
    *   Define as classes que representam os nós da Abstract Syntax Tree.
    *   Cada classe corresponde a uma construção sintática do programa (e.g., `ProgramNode`).

## Instalação e Uso

### Pré-requisitos

Certifique-se de ter o Python instalado. Recomenda-se o uso de um ambiente virtual:

```bash
python3 -m venv venv
source venv/bin/activate
```

### Instalação de Dependências

`pip install -r requirements.txt`

### Executando o Compilador

`python3 src/yaccer.py <test_path>` 

`python3 run_benchmarks.py`