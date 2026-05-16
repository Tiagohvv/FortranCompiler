#import "template.typ": *


// ----------------------------------------------------------------------
// CAPA
// ----------------------------------------------------------------------


#show: project.with(
  title: "Relatório TP | Processamento de linguagens | 2025/2026",
  authors: (
    "Nuno Fernandes
(A107317)",
    "Pedro Esteves
(A106839)",
    "Tiago Alves
(A106883)",
  ),
  logo:"eeum.png",
)

#set heading(numbering: "1.")

// ----------------------------------------------------------------------
// ÍNDICES
// ----------------------------------------------------------------------

// #{  show outline.entry.where(level: 1): it => {
//     v(5pt)
//     strong(it)
//   }

//   outline(
//     title: [Índice]
//   )
// }

// #v(-0.4em)
// #outline(
//   title: none,
//   target: figure.where(kind: "attachment"),
//   indent: n => 1em,
// )

// #outline(
//   title: [Lista de Figuras],
//   target: figure.where(kind: image),
// )

// #outline(
//   title: [Lista de Tabelas],
//   target: figure.where(kind: table),
// )

// // Reiniciar numeração para o conteúdo
// #set page(numbering: "1", number-align: center)
// #counter(page).update(1)

// #set enum(indent: 2em)
// #set enum(numbering: "1.1.", full: true)
// #set list(indent: 2em)
// #set par(first-line-indent: 1em, justify: true)

// ----------------------------------------------------------------------
// CONTEÚDO DO RELATÓRIO
// ----------------------------------------------------------------------
#set page(numbering: "1", number-align: center)
#counter(page).update(1)

= Introdução

Este documento descreve o Trabalho Prático da disciplina de Processamento de Linguagens, inserida no 2.º Semestre do 3.º Ano da Licenciatura em Engenharia Informática da Universidade do Minho, referente ao ano letivo 2025/2026.


O projeto tem como objetivo a construção de um compilador para a linguagem Fortran 77 ou Fortran 90 (_free form_), como nos foi dada a opção de escolher qual destas duas versões suportar escolhemos implementar a _free from_, ou seja Fortran 90, já que esta é mais recente e tem uma sintaxe mais moderna.  O programa deve ser capaz de reconhecer a declaração de tipos e variáveis, expressões aritméticas, lógicas e relacionais, comandos de controlo de fluxo, operações de _Input/Output_ básicas e a definição e chamada de subprogramas.


O objetivo central foi implementar uma cadeia de compilação estruturada com as seguintes etapas, análise léxica, identificação e classificação dos elementos básicos da linguagem, análise sintática, verificação da estrutura gramatical do código e análise semântica, validação do significado e coerência do programa e por fim é necessário a geração de código destinado a ser usado a uma máquina virtual fornecida para o efeito.


= Fortran 90

Depois de tomar a decisão de utilizar o Fortran 90, achamos interessante implementar algumas funcionalidades que não eram requesito do trabalho, o que fez com que acabássemos por implementar um subconjunto da linguagem Fortran 90. Outro dos pontos que levou a esta escolha de implementação é que o Fortran 90 é uma extensão do Fortran 77, incorporando todas as suas funcionalidades e introduzindo melhorias significativas, como o formato livre de escrita, os operadores relacionais simbólicos (<, <=, ==, /=) ou a declaração de _arrays_ com limites inferiores arbitrários. Esta retrocompatibilidade significa que, ao decidir  implementar o subconjunto de Fortran 90 aqui descrito, o compilador é capaz de processar todos os programas escritos em Fortran 77, desde que estes não recorram a funcionalidades que não foram incluídas no âmbito do projeto. 


== Estrutura do Programa
O programa suporta a definição de um programa principal, com ou sem a instrução inicial `PROGRAM`, bem como a definição de subprogramas autónomos do tipo `SUBROUTINE` e `FUNCTION`, que podem ser declarados antes ou após o bloco principal. A _flag_ `RECURSIVE`, que permite a definição de subprogramas recursivos, é igualmente reconhecida e registada na tabela de símbolos.

Quanto a estrutura de colunas o nosso programa segue a forma _free form_ do Fortran 90, ignorando por completo indentação e a estrutura de colunas rígida do Fortran 77, o que significa que qualquer programa das duas versões do Fortran é suportado.

== Tipos de Dados e Declarações
São suportados os tipos base da linguagem: `INTEGER`, `REAL`, `LOGICAL` e `CHARACTER`, incluindo suas as variantes. A declaração de _arrays_ com dimensões explícitas, como A(10) ou A(0:9), e com dimensões assumidas, como A(), está igualmente implementada, assim como _arrays_ multidimensionais. As constantes são suportadas através da instrução `PARAMETER`. Todos estes tipos e mecanismos de declaração estão no Fortran 77, apenas foi introduzido do Fortran 90 a possibilidade de especificar o limite inferior de um _array_ com um valor arbitrário e a inicialização de variáveis diretamente na declaração.

== Controlo de Fluxo
O compilador implementa as estruturas de controlo de fluxo mais relevantes da linguagem. As instruções condicionais estão definidas em dois formatos: `IF` ... `THEN` ... `ELSE IF` ... `ELSE` ... `END IF`, com suporte a múltiplas cláusulas `ELSE IF` em cadeia, e o `IF` único, que executa uma instrução simples com base numa condição. Ambas as versões já estavam presentes no Fortran 77.

Para os ciclos, são suportadas três variantes do `DO`: 

- ciclo com controlo de iteração e corpo delimitado por `END DO` ou `ENDDO`
- ciclo com _label_ numérica
- ciclo `DO` infinito sem controlo de iteração
 
O controlo de iteração suporta passo explícito, com a forma `DO` var = início, fim, passo. O `ENDDO` como palavra-chave e o ciclo `DO` sem _label_ e o `DO WHILE` são introduções do Fortran 90 já o ciclo com _label_ é a forma clássica do Fortran 77. 

As instruções `GOTO`, `CONTINUE`, `STOP` e `RETURN` estão também implementadas.

== Expressões
O compilador suporta todas as expressões da linguagem, incluindo operações aritméticas, operações relacionais nas duas notações, a clássica (`.LT.`, `.LE.`, `.EQ.`, `.NE.`, `.GT.`, `.GE.`) e a notação simbólica (<, <=, ==, /=, >, >=), operações lógicas (`.AND.`, `.OR.`, `.NOT.`, `.EQV.`, `.NEQV.`) e concatenação de strings (\/\/). Os operadores simbólicos relacionais e o operador de concatenação \/\/ são introduções do Fortran 90, tudo o resto já existia no Fortran 77.

== Input/Output
As instruções de entrada e saída suportadas são o `PRINT` e o `READ`, correspondendo à forma mais simples de I/O com formato livre. Estas instruções estavam já presentes no Fortran 77. 

== Análise Semântica
Do ponto de vista semântico, o compilador mantém uma tabela de símbolos organizada em âmbitos aninhados. A instrução `IMPLICIT NONE`, introduzida pelo Fortran 90, está suportada e desativa a tipagem implícita no âmbito em que é declarada. Na ausência desta declaração, o compilador aplica a regra do Fortran clássico, classificando automaticamente como `INTEGER` as variáveis cujo nome começa por I, J, K, L, M ou N, e como `REAL` as restantes.


= Lexer

A análise léxica foi implementada utilizando a biblioteca ply.lex. Nesta fase o código-fonte Fortran é transformado em uma sequência de _tokens_, que serão posteriormente processados pelo analisador sintático.

A construção do _lexer_ baseou-se em expressões regulares para reconhecer os diferentes elementos da linguagem, nomeadamente:
- identificadores e palavras-chave reservadas
- inteiros (`ICON`)
- reais (`RDCON`)
- _strings_ delimitados por plicas (`SCON`)
- operadores aritméticos, relacionais e lógicos
- delimitadores
- operadores especiais como \* e \// 

As palavras-chave reservadas foram implementadas através de um dicionário, que mapeia os seus nomes para os _tokens_ correspondentes. Depois de reconhecido um identificador este _token_ pode ser considerado como uma palavra-chave ou então, caso este não obtenha correspondência no dicionário é reconhecido como um NAME.

Os operadores lógicos e relacionais de Fortran apresentam uma particularidade, a linguagem permite tanto a notação clássica com pontos como os símbolos modernos do Fortran 90. Ambas as formas foram suportadas nas respetivas funções, utilizando expressões regulares com grupos de alternância e _flags_ de insensibilidade a maiúsculas ou minúsculas.

Para os comentários foram suportadas as três variantes presentes no Fortran 77 e 90, os comentários são  iniciados por !, por C no início da linha, e por \* no início da linha. Em todos os casos, o conteúdo é ignorado e o contador de linhas é devidamente incrementado.

O operador \*\* de potenciação e o \// de concatenação exigiram atenção especial na ordenação das regras, para que \*\*  fosse reconhecido antes do \* simples, evitando ambiguidades na transformação em _tokens_.

= Yaccer


Para processar os tokens produzidos pela fase léxica, foi desenvolvida uma gramática formal no ficheiro yaccer.py, recorrendo à biblioteca ply.yacc. Esta fase corresponde à análise sintática do compilador e tem como objetivo verificar se a sequência de tokens respeita as regras gramaticais do subconjunto de Fortran 90 suportado, construindo simultaneamente a AST correspondente.

As precedências dos operadores foram definidas explicitamente para evitar conflitos, respeitando a hierarquia da linguagem.

== Representação da Estrutura Intermédia (AST)
Para representar as estruturas intermédias do subconjunto de Fortran 90, foi criado um conjunto de classes específicas, todas estas subclasses de uma classe abstrata comum denominada ASTNode. Esta abordagem garante que cada nó da árvore respeita uma base comum, nomeadamente a capacidade de se representar textualmente com suporte a indentação hierárquica, o que facilita a visualização e depuração da árvore durante o processo.


A hierarquia de nós cobre a totalidade das construções sintáticas do subconjunto suportado. No topo encontra-se o nó do programa principal que agrega as unidades de compilação. A partir daí, a árvore ramifica-se a parir do programa principal, aos subprogramas (subroutines e funções) e ao respetivo corpo de instruções. O corpo é composto por construções de dois tipos distintos: declarações de especificação (declarações de tipo, atributos, dimensões de arrays, constantes com PARAMETER) e instruções executáveis (atribuições, ciclos DO, condicionais IF/ELSE, instruções de entrada/saída com READ/WRITE, e chamadas a subprogramas com CALL).

As expressões constituem também uma família própria de nós, abrangendo operações binárias e unárias, acesso a variáveis escalares e a elementos de arrays, chamadas a funções, e literais dos vários tipos primitivos. Esta granularidade permite que fases posteriores do compilador, como a análise semântica ou a geração de código, atravessem a árvore de forma mais uniforme.

A organização modular da AST, em que cada construção da linguagem corresponde a uma classe autónoma com os seus próprios dados, promove a separação de responsabilidades e facilita a extensão do compilador a novas funcionalidades ou linguagens.

== Contexto Semântico (Context)
Para assegurar uma gestão correta do contexto léxico e das entidades declaradas ao longo do programa, foi desenvolvida uma estrutura de contexto semântico organizada em duas camadas: o _Scope_, que representa um âmbito individual, e o _Context_, que gere a _stack_ de âmbitos ativos durante a análise.

Cada âmbito encapsula a sua própria tabela de símbolos, associando nomes de identificadores às respetivas entradas, e mantém também o estado da diretiva IMPLICIT NONE. Quando esta diretiva está ativa, qualquer variável usada sem declaração explícita constitui um erro semântico, caso contrário, aplica-se a regra implícita do Fortran, em que variáveis cujo nome começa por I a N são inteiras e as restantes são reais.
Cada símbolo registado na tabela contém informação detalhada sobre a entidade que representa: o seu tipo Fortran, a sua natureza, as dimensões caso se trate de um _array_, o _INTENT _se for parâmetro de subprograma, o valor inicial se for uma constante, e a linha de declaração para efeitos de diagnóstico de erros. O sistema de análise semântica foi reforçado para gerir corretamente a inferência de tipos em expressões mistas (garantindo que `REAL + INTEGER` resulta em `REAL`) e para identificar com precisão a natureza de identificadores em contextos ambíguos, como distinguir entre um acesso a um elemento de um _array_ dinâmico e uma chamada a uma função externa.

O _Context_ opera como uma pilha de âmbitos. À medida que o compilador entra num novo bloco um novo âmbito é empurrado para o topo da pilha, tornando-se o âmbito ativo. Ao terminar a análise desse bloco, o âmbito é removido e o anterior fica automaticamente ativo. A pesquisa de um símbolo percorre a pilha do topo até à raiz, respeitando assim as regras de visibilidade léxica da linguagem.

Os erros semânticos detetados, como redeclarações, variáveis não declaradas ou âmbitos acedidos ilegalmente, são acumulados numa lista única, permitindo que o compilador os reporte todos no final em vez de abortar à primeira ocorrência. Esta abordagem torna o processo de análise mais informativo para o utilizador.

== Geração de Código para a Máquina Virtual

A geração de código para a máquina virtual é feita diretamente a partir da AST, através do método `to_vm` definido nos nós presentes no ficheiro astree.py. Assim, cada construção da linguagem fica responsável por traduzir a sua própria semântica para instruções da máquina virtual, mantendo a geração de código próxima da estrutura sintática que lhe deu origem.

A classe base `ASTNode` define um comportamento genérico para o método `to_vm`, percorrendo os atributos do nó e delegando a geração de código nos filhos que também sejam nós da AST. Este mecanismo funciona como caso base para estruturas simples, enquanto os nós com comportamento específico implementam o seu próprio método para produzir a sequência correta de instruções VM.

Nas declarações, o `TypeDeclarationNode` regista as variáveis no contexto e reserva as posições necessárias na memória da máquina virtual. Para  _arrays_ são calculadas as dimensões e a quantidade total de posições necessárias. Quando o tamanho do _array_ depende de uma variável que só é conhecida em tempo de execução, o código gerado avalia essa expressão e usa a instrução `ALLOCN`, guardando depois o endereço obtido para ser usado nos acessos seguintes.

Nas instruções executáveis, cada nó traduz a operação correspondente para a VM. As estruturas de controlo de fluxo usam _labels_ geradas pelo contexto para representar saltos condicionais e incondicionais internos. Além destes, o compilador suporta agora rótulos de instrução (statement labels) do Fortran (ex: `20 CONTINUE`), implementados através do nó `LabeledStatementNode`, que emite um rótulo correspondente na VM (`label20:`) permitindo o uso de instruções `GOTO`.

As atribuições avaliam primeiro a expressão do lado direito e de seguida guardam o valor na posição da variável ou no endereço calculado para um elemento de _array_. As instruções de entrada e saída geram as operações de acordo com o tipo de dados envolvidos. O compilador segue agora um alinhamento estrito com o conjunto de instruções da Máquina Virtual: se algum dos operandos for do tipo `REAL`, são utilizadas instruções específicas para ponto flutuante (`FADD`, `FSUB`, `FMUL`, `FDIV`) e para comparações (`FSUP`, `FINF`, `FSUPEQ`, `FINFEQ`).

As estruturas de controlo de fluxo usam _labels_ geradas pelo contexto para representar saltos condicionais e incondicionais. As expressões também são geradas de forma recursiva. Os literais colocam diretamente o seu valor na pilha e as variáveis carregam o valor a partir do endereço guardado no contexto, e as operações binárias avaliam primeiro os dois operandos aplicando depois a instrução correspondente. 

Além disso, o compilador suporta a utilização de uma biblioteca de funções auxiliares. Esta biblioteca foi expandida para incluir operações comuns do Fortran 90, como a potenciação (`pow`), o resto da divisão (`mod`), funções trigonométricas (`sin`, `cos`, `tan`), logaritmos (`log`, `log10`) e raízes quadradas (`sqrt`). Para garantir a integridade dos tipos na VM, funções como o valor absoluto e o sinal possuem versões distintas para inteiros (`ABS`, `SIGN`) e reais (`FABS`, `FSIGN`), assim como as funções de comparação `MIN`/`FMIN` e `MAX`/`FMAX`. Estas funções estão definidas em ficheiros Fortran na pasta `utils`, sendo compiladas pelo próprio compilador e integradas no resultado final.


Os subprogramas também possuem geração própria. As `SUBROUTINE` e `FUNCTION` criam um novo âmbito, ajustam os _offsets_ dos parâmetros, geram o corpo e terminam com `RETURN` quando este não foi emitido explicitamente. Durante esta fase o contexto guarda temporariamente o estado anterior para que os _offsets_ e a informação do programa principal sejam restaurados no fim do subprograma.

Apesar de a maior parte da geração estar nos métodos `to_vm` das classes, a montagem final do programa não é feita dentro da AST. O método `ast.to_vm(context)` gera apenas o corpo correspondente aos nós da árvore. Depois, uma função  presente no yaccer.py, acrescenta as alocações iniciais, a instrução `START`, o `STOP` final e as funções auxiliares necessárias. Desta forma a AST fica responsável pela tradução das construções da linguagem, enquanto a camada final do compilador organiza o programa completo que será executado pela máquina virtual.

== Otimizações

Para tornar o código mais eficiente, o compilador aplica as seguintes otimizações:

- *Cálculo de constantes*: Operações entre números fixos (ex: `1 + 2`) são resolvidas logo na árvore sintática, evitando cálculos desnecessários na máquina virtual.
- *Simplificação de instruções*: O código final é analisado para simplificar instruções, como combinar várias operações matemáticas seguidas numa só (ex: como somar e subtrair o mesmo valor logo a seguir).
- *Eliminação de Código Morto*: Instruções que nunca seriam executadas, como código dentro de blocos `IF(.FALSE.)`, são detetadas e removidas.
- *Limpeza de Saltos*: Saltos incondicionais que apontam para a linha imediatamente a seguir são eliminados.



= Gramática

== Declaração de Variáveis

As declarações de variáveis em Fortran 90 combinam o tipo base com uma lista de entidades, cada uma podendo ser um escalar simples, um array com dimensões explícitas ou uma variável com valor de inicialização. A regra central da gramática é:

#block(
  inset: 8pt,
  fill: rgb("0074d920")
)[
`typeDeclarationStmt : typeSpec entityDeclList`]

Os tipos suportados incluem `INTEGER`, `REAL`, `LOGICAL`, `CHARACTER` e `CHARACTER * n` para strings de comprimento fixo:

#block(
  inset: 8pt,
  fill: rgb("0074d920")
)[
```
typeSpec
    : INTEGER
    | REAL
    | LOGICAL
    | CHARACTER
    | CHARACTER STAR charLength
    | CHARACTER LPAREN expression RPAREN
```]

Cada entidade na lista, derivada da regra `entityDeclList : entityDecl (COMMA entityDecl)*` , pode assumir as seguintes formas:

#block(
  inset: 8pt,
  fill: rgb("0074d920")
)[
```
entityDecl
    : objectName
    | objectName LPAREN arraySpec RPAREN
    | objectName STAR charLength
    | objectName LPAREN arraySpec RPAREN STAR charLength
    | objectName ASSIGN expression
    | objectName LPAREN arraySpec RPAREN ASSIGN expression
```]

As especificações de arrays suportam tanto a forma de limite único (`INTEGER A(10)`) como a forma com limite inferior e superior explícitos (`INTEGER B(0:9)`), bem como dimensões assumidas com `*` para parâmetros de subprogramas.

#block(
  inset: 8pt,
  fill: rgb("0074d920")
)[
```
arraySpec
    : explicitShapeSpecList
    | assumedSizeSpec

explicitShapeSpec
    : expression COLON expression
    | expression

assumedSizeSpec
    : STAR
    | expression COLON STAR
    | explicitShapeSpecList COMMA STAR
    | explicitShapeSpecList COMMA expression COLON STAR
```]

Arrays multidimensionais são suportados através de listas de especificações separadas por vírgula, via:


#block(
  inset: 8pt,
  fill: rgb("0074d920")
)[
`explicitShapeSpecList : explicitShapeSpec (COMMA explicitShapeSpec)*`]

As constantes são tratadas através da instrução `PARAMETER`, reconhecida pela regra:

#block(
  inset: 8pt,
  fill: rgb("0074d920")
)[
`parameterStmt : PARAMETER LPAREN namedConstantDefList RPAREN`

`namedConstantDef : NAME ASSIGN expression`]

Cada definição associa um nome a uma expressão constante, sendo armazenada no contexto semântico como um símbolo do tipo `PARAMETER`.


== Condicionais

As estruturas condicionais são implementadas em duas formas:
- IF de bloco
- IF de linha única.

O IF de bloco é tratado pela regra `ifConstruct`, que cobre a forma completa com cláusulas `ELSE IF` em cadeia e um `ELSE` final opcional:

#block(
  inset: 8pt,
  fill: rgb("0074d920")
)[
```
ifConstruct : ifThenStmt body elseIfConstruct* elseConstruct? endIfStmt
            | ifThenStmt endIfStmt

ifThenStmt  : IF LPAREN expression RPAREN THEN
elseIfStmt  : ELSEIF LPAREN expression RPAREN THEN
            | ELSE IF LPAREN expression RPAREN THEN
            
elseStmt    : ELSE

endIfStmt   : ENDIF | END IF
```]
O nó `IfConstructNode` agrega a cláusula `IF THEN` inicial (`IfThenNode`), uma lista de cláusulas `ELSE IF` (`ElseIfNode`) e um `ELSE` final opcional (`ElseNode`).

O IF de linha única (`ifStmt`) permite executar uma única instrução de ação com base numa condição, sem necessidade de `THEN` ou `END IF`:

#block(
  inset: 8pt,
  fill: rgb("0074d920")
)[
`ifStmt : IF LPAREN expression RPAREN actionStmt`]




== Ciclos

O compilador suporta as duas formas principais de ciclos `DO` em Fortran 90. O ciclo `DO` de bloco sem _label_ encapsula o corpo entre `DO` e `END DO` ou `ENDDO`, com controlo de iteração opcional:

#block(
  inset: 8pt,
  fill: rgb("0074d920")
)[
```
blockDoConstruct : DO commaLoopControl? body endDoStmt
endDoStmt        : ENDDO | END DO
```]

O ciclo `DO` com label suporta a forma _legacy_, onde o fim do ciclo é marcado por uma instrução com o _label_ numérico correspondente seguida opcionalmente de `CONTINUE`:

#block(
  inset: 8pt,
  fill: rgb("0074d920")
)[
`labelDoStmt : DO ICON commaLoopControl body ICON actionStmt`]

O controlo de iteração (`loopControl`) pode incluir um passo explícito além dos valores inicial e final, ou assumir a forma `WHILE`:

#block(
  inset: 8pt,
  fill: rgb("0074d920")
)[
```
loopControl
    : NAME ASSIGN expression COMMA expression
    | NAME ASSIGN expression COMMA expression COMMA expression
    | WHILE LPAREN expression RPAREN

commaLoopControl : COMMA? loopControl
```]

O `BlockDoNode` e o `LabelDoNode` armazenam o controlo de iteração e o corpo do ciclo. É ainda suportado o ciclo `DO` infinito, sem controlo de iteração, cujo `loop_control` fica a `None`.

== Subprogramas - SUBROUTINE e FUNCTION

A estrutura do compilador suporta subprogramas como unidades de compilação autónomas, podendo ser definidos antes ou após o programa principal. A gramática reconhece subroutines e functions como variantes de `programUnit`, a par do programa principal:

#block(
  inset: 8pt,
  fill: rgb("0074d920")
)[
```
programUnit
    : mainProgram
    | functionSubprogram
    | subroutineSubprogram
```]

A subroutine é reconhecida pela regra:

#block(
  inset: 8pt,
  fill: rgb("0074d920")
)[
```
subroutineSubprogram
    : SUBROUTINE NAME subroutineParList body? endSubroutineStmt

subroutineParList
    : LPAREN subroutinePars? RPAREN
    |

subroutinePars : NAME (COMMA NAME)*

endSubroutineStmt
    : END
    | END SUBROUTINE NAME?
```]

A instrução de fecho aceita opcionalmente o nome do subprograma, permitindo tanto este como o `END` simples. O nó resultante `SubroutineNode` armazena o nome, a lista de parâmetros formais, o corpo e a flag `recursive`.


Já as funções suportam a declaração do tipo de retorno diretamente no cabeçalho:

#block(
  inset: 8pt,
  fill: rgb("0074d920")
)[
```
functionSubprogram
    : FUNCTION NAME functionRange
    | typeSpec FUNCTION NAME functionParList body? endFunctionStmt
    | typeSpec FUNCTION NAME functionParList endFunctionStmt

functionParList : LPAREN functionPars? RPAREN
functionPars    : NAME (COMMA NAME)*

endFunctionStmt
    : END FUNCTION NAME?
    | END
```]

O nó `FunctionNode` armazena o tipo de retorno, o nome, os parâmetros, o corpo e opcionalmente uma variável de resultado alternativa. A chamada a uma _subroutine_ é feita através da instrução `CALL`, enquanto as funções são invocadas como expressões através de `ArrayAccessNode`.

Para resolver a ambiguidade sintática do Fortran entre acesso a _arrays_ e chamadas de função (ambos usam `NAME(args)`), o compilador consulta a tabela de símbolos: se o nome estiver declarado como um _array_, é gerado código de acesso à memória, caso contrário, é gerada uma chamada de _subroutine_.


= Utilização

Para instalar as dependências necessárias à execução do nosso programa basta executar o seguinte comando: `pip install -r requirements.txt` .

Para executar apenas um dos ficheiros Fortran, utilize:
`python3 src/yaccer.py <test_path>` 

Caso se pretenda executar todos os testes disponíveis utilizar: `python3 run_benchmarks.py`

== Validação e Benchmarking

Para garantir a estabilidade do compilador e avaliar o impacto das otimizações, foi desenvolvida uma infraestrutura de testes automáticos (`run_benchmarks.py`). Este script percorre todos os ficheiros na pasta `tests/` e gera para cada um:
- A árvore sintática (AST) em formato de texto.
- O código VM original (pré-otimização).
- O código VM otimizado (pós-otimização).

Esta ferramenta permitiu identificar e corrigir problemas.

= Conclusão

Por fim, consideramos que o objetivo principal do trabalho foi cumprido, tendo sido desenvolvido um compilador capaz de reconhecer e processar um subconjunto relevante de Fortran 90, desde a análise léxica e sintática até à construção da AST, validação semântica e geração de código para a máquina virtual.

Ao longo do desenvolvimento foi possível implementar as principais estruturas da linguagem, incluindo declarações de variáveis e _arrays_, expressões aritméticas, lógicas e relacionais, instruções de entrada e saída, condicionais, ciclos e subprogramas. A escolha de suportar a forma _free form_ de Fortran 90 permitiu ainda incluir algumas funcionalidades mais modernas, mantendo compatibilidade com construções clássicas de Fortran 77 dentro do subconjunto suportado.

A organização do compilador em fases distintas tornou o projeto mais simples de compreender e de evoluir. O _lexer_ ficou responsável pela identificação dos elementos básicos da linguagem, o _parser_ pela aplicação das regras gramaticais e construção da AST, o contexto semântico pela gestão dos símbolos e dos âmbitos, e os métodos `to_vm` pela tradução das construções da linguagem para instruções da máquina virtual. Todas estas funcionalidades estão refletidas nos testes presentes no projeto, que são casos de uso do programa.
