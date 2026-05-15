# Compilador Simple Fortran

Este projeto é um compilador para uma linguagem derivada de Fortran, implementado em Python usando PLY (Python Lex-Yacc).

## Estrutura do Projeto

O projeto está organizado em três componentes principais:

1.  **Lexer (`lexer.py`)**:
    *   Responsável por analisar lexicalmente o código-fonte.
    *   Tokeniza palavras-chave, operadores, identificadores, literais numéricos e strings.
    *   Lida com comentários (iniciados por `!`) e espaços em branco.

2.  **Yacc (`yaccer.py`)**:
    *   Responsável pela análise sintática do código-fonte.
    *   Constrói uma Abstract Syntax Tree (AST) que representa a estrutura do programa.
    *   Define a gramática da linguagem, incluindo estruturas de controle (DO, IF) e declarações (TYPE, PARAMETER).

3.  **AST (`astree.py`)**:
    *   Define as classes que representam os nós da Abstract Syntax Tree.
    *   Cada classe corresponde a uma construção sintática do programa (e.g., `ProgramNode`, `AssignmentNode`, `IfNode`).

## Instalação e Uso

### Pré-requisitos

Certifique-se de ter o Python instalado. Recomenda-se o uso de um ambiente virtual:

```bash
python3 -m venv venv
source venv/bin/activate
```

### Instalação de Dependências

O projeto requer a biblioteca `ply`:

```bash
pip install ply
```

### Executando o Compilador

Para analisar um arquivo Fortran de exemplo (e.g., `tests/test1.f90`) e gerar o AST:

```bash
python3 src/yaccer.py tests/test1.f90
```


## Contribuições

Este projeto é um exercício acadêmico para o curso de Processamento de Linguagens.

## Todo

- Remover strings que já não vão mais ser usadas
- Otimizar o código
- Adicionar mais testes