program
    : executableProgram EOF
    ;

executableProgram
    : programUnit+
    ;

programUnit
    : mainProgram
    | functionSubprogram
    | subroutineSubprogram
    ;

mainProgram
    : programStmt? mainRange
    ;

programStmt
    : PROGRAM NAME
    ;

mainRange
    : body endProgramStmt
    | endProgramStmt
    ;

endProgramStmt
    : END PROGRAM NAME?
    | END
    ;

body
    : bodyConstruct+
    ;

bodyConstruct
    : specificationPartConstruct
    | executableConstruct
    ;

specificationPartConstruct
    : typeDeclarationStmt
    | parameterStmt
    ;

executableConstruct
    : actionStmt
    | doConstruct
    | ifConstruct
    | ICON actionStmt
    | ICON doConstruct
    | ICON ifConstruct
    ;

typeDeclarationStmt
    : typeSpec entityDeclList
    ;

entityDeclList
    : entityDecl (COMMA entityDecl)*
    ;

entityDecl
    : objectName
    | objectName LPAREN arraySpec RPAREN
    | objectName STAR charLength
    | objectName LPAREN arraySpec RPAREN STAR charLength
    | objectName ASSIGN expression
    | objectName LPAREN arraySpec RPAREN ASSIGN expression
    ;

objectName
    : NAME
    ;

typeSpec
    : INTEGER
    | REAL
    | DOUBLEPRECISION
    | LOGICAL
    | CHARACTER
    | CHARACTER STAR charLength
    | CHARACTER LPAREN expression RPAREN
    ;

charLength
    : LPAREN expression RPAREN
    | ICON
    ;

arraySpec
    : explicitShapeSpecList
    | assumedSizeSpec
    ;

explicitShapeSpecList
    : explicitShapeSpec (COMMA explicitShapeSpec)*
    ;

explicitShapeSpec
    : expression COLON expression
    | expression
    ;

assumedSizeSpec
    : STAR
    | expression COLON STAR
    | explicitShapeSpecList COMMA STAR
    | explicitShapeSpecList COMMA expression COLON STAR
    ;

parameterStmt
    : PARAMETER LPAREN namedConstantDefList RPAREN
    ;

namedConstantDefList
    : namedConstantDef (COMMA namedConstantDef)*
    ;

namedConstantDef
    : NAME ASSIGN expression
    ;

assignmentStmt
    : NAME ASSIGN expression
    | NAME LPAREN sectionSubscriptList RPAREN ASSIGN expression
    ;

ifConstruct
    : ifThenStmt body elseIfConstruct* elseConstruct? endIfStmt
    | ifThenStmt endIfStmt
    ;

ifThenStmt
    : IF LPAREN expression RPAREN THEN
    ;

elseIfConstruct
    : elseIfStmt body?
    ;

elseIfStmt
    : ELSEIF LPAREN expression RPAREN THEN
    | ELSE IF LPAREN expression RPAREN THEN
    ;

elseConstruct
    : elseStmt body?
    ;

elseStmt
    : ELSE
    ;

endIfStmt
    : ENDIF
    | END IF
    ;

ifStmt
    : IF LPAREN expression RPAREN actionStmt
    ;

doConstruct
    : labelDoStmt
    | blockDoConstruct
    ;

labelDoStmt
    : DO ICON commaLoopControl body ICON actionStmt
    ;

blockDoConstruct
    : DO commaLoopControl? body endDoStmt
    ;

endDoStmt
    : ENDDO
    | END DO
    ;

commaLoopControl
    : COMMA? loopControl
    ;

loopControl
    : NAME ASSIGN expression COMMA expression commaExpr?
    | WHILE LPAREN expression RPAREN
    ;

commaExpr
    : COMMA expression
    ;

gotoStmt
    : GOTO ICON
    | GO TO ICON
    ;

continueStmt
    : CONTINUE
    ;

stopStmt
    : STOP
    | STOP ICON
    | STOP SCON
    ;

printStmt
    : PRINT STAR COMMA outputItemList
    | PRINT STAR
    ;

outputItemList
    : outputItem (COMMA outputItem)*
    ;

outputItem
    : expression
    ;

readStmt
    : READ STAR COMMA inputItemList
    | READ LPAREN STAR COMMA STAR RPAREN inputItemList?
    ;

inputItemList
    : inputItem (COMMA inputItem)*
    ;

inputItem
    : NAME
    | NAME LPAREN sectionSubscriptList RPAREN
    ;

returnStmt
    : RETURN
    ;

subroutineSubprogram
    : SUBROUTINE NAME subroutineParList body? endSubroutineStmt
    ;

subroutineParList
    : LPAREN subroutinePars? RPAREN
    |
    ;

subroutinePars
    : NAME (COMMA NAME)*
    ;

endSubroutineStmt
    : END
    | END SUBROUTINE NAME?
    ;

callStmt
    : CALL NAME
    | CALL NAME LPAREN subroutineArgList? RPAREN
    ;

subroutineArgList
    : subroutineArg (COMMA subroutineArg)*
    ;

subroutineArg
    : expression
    ;

functionSubprogram
    : FUNCTION NAME functionRange
    | typeSpec FUNCTION NAME functionParList body? endFunctionStmt
    | typeSpec FUNCTION NAME functionParList endFunctionStmt   
    ;

functionRange
    : functionParList body? endFunctionStmt
    ;

functionParList
    : LPAREN functionPars? RPAREN
    ;

functionPars
    : NAME (COMMA NAME)*
    ;

endFunctionStmt
    : END FUNCTION NAME?
    | END
    ;

expression
    : level5Expr
    ;

level5Expr
    : equivOperand ((NEQV | EQV) equivOperand)*
    ;

equivOperand
    : orOperand (LOR orOperand)*
    ;

orOperand
    : andOperand (LAND andOperand)*
    ;

andOperand
    : LNOT? level4Expr
    ;

level4Expr
    : level3Expr (relOp level3Expr)*
    ;

relOp
    : LT | LE | EQ | NE | GT | GE
    ;

level3Expr
    : level2Expr (CONCATOP level2Expr)*
    ;

level2Expr
    : sign? addOperand ((PLUS | MINUS) addOperand)*
    ;

sign
    : PLUS
    | MINUS
    ;

addOperand
    : multOperand ((STAR | DIV) multOperand)*
    ;

multOperand
    : primary (POWER primary)*
    ;

primary
    : unsignedArithmeticConstant
    | SCON
    | logicalConstant
    | NAME
    | NAME LPAREN sectionSubscriptList RPAREN
    | NAME LPAREN RPAREN
    | LPAREN expression RPAREN
    ;

sectionSubscriptList
    : sectionSubscript (COMMA sectionSubscript)*
    ;

sectionSubscript
    : expression
    | expression? COLON expression?
    | expression? COLON expression COLON expression
    ;

logicalConstant
    : TRUE
    | FALSE
    ;

unsignedArithmeticConstant
    : ICON
    | RDCON
    ;
