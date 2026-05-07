import argparse
import os
import sys

import ply.yacc as yacc
from lexer import lexer, tokens
from astree import *
from context import Context
from utils_loader import load_utilities

# ─────────────────────────────────────────────────────────────
# Precedências
# ─────────────────────────────────────────────────────────────

precedence = (
    ('left',  'EQV', 'NEQV'),
    ('left',  'LOR'),
    ('left',  'LAND'),
    ('right', 'LNOT'),
    ('left',  'LT', 'LE', 'EQ', 'NE', 'GT', 'GE'),
    ('left',  'CONCATOP'),
    ('left',  'PLUS', 'MINUS'),
    ('left',  'STAR', 'DIV'),
    ('right', 'POWER'),
    ('right', 'UMINUS', 'UPLUS'),
)


# ═══════════════════════════════════════════════════════════════
# Estrutura de topo
# ═══════════════════════════════════════════════════════════════

def p_program(p):
    """program : executableProgram"""
    p[0] = ProgramNode(units=p[1])


def p_executableProgram(p):
    """executableProgram : programUnit
                         | executableProgram programUnit"""
    if len(p) == 2:
        p[0] = [p[1]]
    else:
        p[0] = p[1] + [p[2]]


def p_programUnit(p):
    """programUnit : mainProgram
                   | functionSubprogram
                   | subroutineSubprogram"""
    p[0] = p[1]


# ═══════════════════════════════════════════════════════════════
# Programa principal
# ═══════════════════════════════════════════════════════════════

def p_mainProgram_named(p):
    """mainProgram : PROGRAM NAME mainRange
                   | PROGRAM mainRange"""
    if len(p) == 4:
        body, subs = p[3]
        p[0] = MainProgramNode(name=p[2], body=body, internal_subprograms=subs)
    else:
        body, subs = p[2]
        p[0] = MainProgramNode(name=None, body=body, internal_subprograms=subs)

def p_mainRange_body(p):
    """mainRange : body endProgramStmt"""
    p[0] = (p[1], [])


def p_mainRange_empty(p):
    """mainRange : endProgramStmt"""
    p[0] = (None, [])


def p_endProgramStmt(p):
    """endProgramStmt : END
                      | END PROGRAM
                      | END PROGRAM NAME"""
    p[0] = None




# ═══════════════════════════════════════════════════════════════
# DO
# ═══════════════════════════════════════════════════════════════

def p_doConstruct(p):
    """doConstruct : labelDoStmt
                   | blockDoConstruct"""
    p[0] = p[1]


def p_labelDoStmt(p):
    """labelDoStmt : DO ICON commaLoopControl body ICON actionStmt"""
    p[0] = LabelDoNode(label=p[2], loop_control=p[3], body=p[4], end_label=p[5], end_action=p[6])


def p_blockDoConstruct_unlabeled(p):
    """blockDoConstruct : DO commaLoopControl body endDoStmt"""
    p[0] = BlockDoNode(do_label=None, loop_control=p[2], body=p[3])


def p_blockDoConstruct_no_control(p):
    """blockDoConstruct : DO body endDoStmt"""
    p[0] = BlockDoNode(do_label=None, loop_control=None, body=p[2])


def p_endDoStmt(p):
    """endDoStmt : ENDDO
                 | END DO"""
    p[0] = None


def p_commaLoopControl_with_comma(p):
    """commaLoopControl : COMMA loopControl"""
    p[0] = p[2]


def p_commaLoopControl_no_comma(p):
    """commaLoopControl : loopControl"""
    p[0] = p[1]


def p_loopControl_iter(p):
    """loopControl : NAME ASSIGN expression COMMA expression"""
    p[0] = IterLoopControlNode(var=p[1], start=p[3], stop=p[5])


def p_loopControl_iter_step(p):
    """loopControl : NAME ASSIGN expression COMMA expression COMMA expression"""
    p[0] = IterLoopControlNode(var=p[1], start=p[3], stop=p[5], step=p[7])


def p_loopControl_while(p):
    """loopControl : WHILE LPAREN expression RPAREN"""
    p[0] = WhileLoopControlNode(condition=p[3])

    


# ═══════════════════════════════════════════════════════════════
# Corpo
# ═══════════════════════════════════════════════════════════════

def p_body_one(p):
    """body : bodyConstruct"""
    p[0] = BodyNode(constructs=[p[1]])


def p_body_many(p):
    """body : body bodyConstruct"""
    p[1].constructs.append(p[2])
    p[0] = p[1]


def p_bodyConstruct_spec(p):
    """bodyConstruct : specificationPartConstruct"""
    p[0] = p[1]


def p_bodyConstruct_exec(p):
    """bodyConstruct : executableConstruct"""
    p[0] = p[1]


def p_specificationPartConstruct(p):
    """specificationPartConstruct : typeDeclarationStmt
                                  | parameterStmt"""
    p[0] = p[1]


def p_executableConstruct(p):
    """executableConstruct : actionStmt
                           | doConstruct
                           | ifConstruct
                           | ICON actionStmt
                           | ICON doConstruct
                           | ICON ifConstruct"""
    if len(p) == 2:
        p[0] = p[1]
    else:
        p[0] = p[2]

def p_actionStmt(p):
    """actionStmt : assignmentStmt
                  | callStmt
                  | continueStmt
                  | gotoStmt
                  | ifStmt
                  | printStmt
                  | readStmt
                  | returnStmt
                  | stopStmt"""
    p[0] = p[1]


# ═══════════════════════════════════════════════════════════════
# Declarações de tipo
# ═══════════════════════════════════════════════════════════════

def p_typeDeclarationStmt(p):
    """typeDeclarationStmt : typeSpec entityDeclList"""
    p[0] = TypeDeclarationNode(type_spec=p[1], attrs=[], entities=p[2])


def p_entityDeclList_one(p):
    """entityDeclList : entityDecl"""
    p[0] = [p[1]]


def p_entityDeclList_many(p):
    """entityDeclList : entityDeclList COMMA entityDecl"""
    p[0] = p[1] + [p[3]]


def p_entityDecl_scalar(p):
    """entityDecl : NAME"""
    p[0] = EntityDeclNode(name=p[1])


def p_entityDecl_array(p):
    """entityDecl : NAME LPAREN arraySpec RPAREN"""
    p[0] = EntityDeclNode(name=p[1], array_spec=p[3])


def p_entityDecl_char(p):
    """entityDecl : NAME STAR charLength"""
    p[0] = EntityDeclNode(name=p[1], char_length=p[3])


def p_entityDecl_array_char(p):
    """entityDecl : NAME LPAREN arraySpec RPAREN STAR charLength"""
    p[0] = EntityDeclNode(name=p[1], array_spec=p[3], char_length=p[6])


def p_entityDecl_init(p):
    """entityDecl : NAME ASSIGN expression"""
    p[0] = EntityDeclNode(name=p[1], init_expr=p[3])


def p_entityDecl_array_init(p):
    """entityDecl : NAME LPAREN arraySpec RPAREN ASSIGN expression"""
    p[0] = EntityDeclNode(name=p[1], array_spec=p[3], init_expr=p[6])


def p_typeSpec_integer(p):
    """typeSpec : INTEGER"""
    p[0] = TypeSpecNode(name='INTEGER')


def p_typeSpec_real(p):
    """typeSpec : REAL"""
    p[0] = TypeSpecNode(name='REAL')


def p_typeSpec_double(p):
    """typeSpec : DOUBLEPRECISION"""
    p[0] = TypeSpecNode(name='DOUBLEPRECISION')


def p_typeSpec_logical(p):
    """typeSpec : LOGICAL"""
    p[0] = TypeSpecNode(name='LOGICAL')


def p_typeSpec_character(p):
    """typeSpec : CHARACTER"""
    p[0] = TypeSpecNode(name='CHARACTER')


def p_typeSpec_character_star(p):
    """typeSpec : CHARACTER STAR charLength"""
    p[0] = TypeSpecNode(name='CHARACTER', char_len=p[3])


def p_typeSpec_character_expr(p):
    """typeSpec : CHARACTER LPAREN expression RPAREN"""
    p[0] = TypeSpecNode(name='CHARACTER', char_len=p[3])


def p_charLength_paren(p):
    """charLength : LPAREN expression RPAREN"""
    p[0] = p[2]


def p_charLength_icon(p):
    """charLength : ICON"""
    p[0] = IntLiteralNode(value=p[1])


def p_arraySpec_explicit(p):
    """arraySpec : explicitShapeSpecList"""
    p[0] = p[1]


def p_arraySpec_assumed(p):
    """arraySpec : assumedSizeSpec"""
    p[0] = p[1]


def p_explicitShapeSpecList_one(p):
    """explicitShapeSpecList : explicitShapeSpec"""
    p[0] = [p[1]]


def p_explicitShapeSpecList_many(p):
    """explicitShapeSpecList : explicitShapeSpecList COMMA explicitShapeSpec"""
    p[0] = p[1] + [p[3]]


def p_explicitShapeSpec_upper(p):
    """explicitShapeSpec : expression"""
    p[0] = ExplicitShapeSpecNode(upper=p[1])


def p_explicitShapeSpec_range(p):
    """explicitShapeSpec : expression COLON expression"""
    p[0] = ExplicitShapeSpecNode(lower=p[1], upper=p[3])


def p_assumedSizeSpec_star(p):
    """assumedSizeSpec : STAR"""
    p[0] = AssumedSizeSpecNode(explicit_dims=[])


def p_assumedSizeSpec_lower_star(p):
    """assumedSizeSpec : expression COLON STAR"""
    p[0] = AssumedSizeSpecNode(explicit_dims=[], lower_star=p[1])


def p_assumedSizeSpec_dims_star(p):
    """assumedSizeSpec : explicitShapeSpecList COMMA STAR"""
    p[0] = AssumedSizeSpecNode(explicit_dims=p[1])


def p_assumedSizeSpec_dims_lower_star(p):
    """assumedSizeSpec : explicitShapeSpecList COMMA expression COLON STAR"""
    p[0] = AssumedSizeSpecNode(explicit_dims=p[1], lower_star=p[3])


# ═══════════════════════════════════════════════════════════════
# PARAMETER
# ═══════════════════════════════════════════════════════════════

def p_parameterStmt(p):
    """parameterStmt : PARAMETER LPAREN namedConstantDefList RPAREN"""
    p[0] = ParameterStmtNode(defs=p[3])


def p_namedConstantDefList_one(p):
    """namedConstantDefList : namedConstantDef"""
    p[0] = [p[1]]


def p_namedConstantDefList_many(p):
    """namedConstantDefList : namedConstantDefList COMMA namedConstantDef"""
    p[0] = p[1] + [p[3]]


def p_namedConstantDef(p):
    """namedConstantDef : NAME ASSIGN expression"""
    p[0] = NamedConstantDefNode(name=p[1], value=p[3])


# ═══════════════════════════════════════════════════════════════
# Atribuição
# ═══════════════════════════════════════════════════════════════

def p_assignmentStmt_scalar(p):
    """assignmentStmt : NAME ASSIGN expression"""
    p[0] = AssignmentNode(name=p[1], subscripts=None, value=p[3])


def p_assignmentStmt_array(p):
    """assignmentStmt : NAME LPAREN sectionSubscriptList RPAREN ASSIGN expression"""
    p[0] = AssignmentNode(name=p[1], subscripts=p[3], value=p[6])


# ═══════════════════════════════════════════════════════════════
# IF
# ═══════════════════════════════════════════════════════════════

def p_ifConstruct_full(p):
    """ifConstruct : ifThenStmt body elseIfConstructList elseConstructOpt endIfStmt"""
    p[0] = IfConstructNode(
        condition=p[1],
        then_body=p[2],
        elseif_clauses=p[3],
        else_body=p[4],
    )


def p_ifConstruct_empty(p):
    """ifConstruct : ifThenStmt endIfStmt"""
    p[0] = IfConstructNode(condition=p[1], then_body=None, elseif_clauses=[], else_body=None)


def p_ifThenStmt(p):
    """ifThenStmt : IF LPAREN expression RPAREN THEN"""
    p[0] = p[3]


def p_elseIfConstructList_empty(p):
    """elseIfConstructList :"""
    p[0] = []


def p_elseIfConstructList_many(p):
    """elseIfConstructList : elseIfConstructList elseIfConstruct"""
    p[0] = p[1] + [p[2]]


def p_elseIfConstruct_body(p):
    """elseIfConstruct : elseIfStmt body"""
    p[0] = ElseIfClauseNode(condition=p[1], body=p[2])


def p_elseIfConstruct_nobody(p):
    """elseIfConstruct : elseIfStmt"""
    p[0] = ElseIfClauseNode(condition=p[1], body=None)


def p_elseIfStmt_elseif(p):
    """elseIfStmt : ELSEIF LPAREN expression RPAREN THEN"""
    p[0] = p[3]


def p_elseIfStmt_else_if(p):
    """elseIfStmt : ELSE IF LPAREN expression RPAREN THEN"""
    p[0] = p[4]


def p_elseConstructOpt_none(p):
    """elseConstructOpt :"""
    p[0] = None


def p_elseConstructOpt_body(p):
    """elseConstructOpt : ELSE body"""
    p[0] = p[2]


def p_endIfStmt(p):
    """endIfStmt : ENDIF
                 | END IF"""
    p[0] = None


def p_ifStmt(p):
    """ifStmt : IF LPAREN expression RPAREN actionStmt"""
    p[0] = IfStmtNode(condition=p[3], action=p[5])



# ═══════════════════════════════════════════════════════════════
# GOTO, CONTINUE, STOP, RETURN
# ═══════════════════════════════════════════════════════════════

def p_gotoStmt(p):
    """gotoStmt : GOTO ICON
                | GO TO ICON"""
    p[0] = GotoNode(label=p[len(p) - 1])


def p_continueStmt(p):
    """continueStmt : CONTINUE"""
    p[0] = ContinueNode()


def p_stopStmt_plain(p):
    """stopStmt : STOP"""
    p[0] = StopNode()


def p_stopStmt_code(p):
    """stopStmt : STOP ICON
                | STOP SCON"""
    p[0] = StopNode(code=p[2])


def p_returnStmt(p):
    """returnStmt : RETURN"""
    p[0] = ReturnNode()


# ═══════════════════════════════════════════════════════════════
# I/O
# ═══════════════════════════════════════════════════════════════

def p_printStmt_list(p):
    """printStmt : PRINT STAR COMMA outputItemList"""
    p[0] = PrintStmtNode(items=p[4])


def p_printStmt_empty(p):
    """printStmt : PRINT STAR"""
    p[0] = PrintStmtNode(items=[])


def p_outputItemList_one(p):
    """outputItemList : outputItem"""
    p[0] = [p[1]]


def p_outputItemList_many(p):
    """outputItemList : outputItemList COMMA outputItem"""
    p[0] = p[1] + [p[3]]


def p_outputItem(p):
    """outputItem : expression"""
    p[0] = p[1]


def p_readStmt_star(p):
    """readStmt : READ STAR COMMA inputItemList"""
    p[0] = ReadStmtNode(items=p[4])


def p_readStmt_parens_list(p):
    """readStmt : READ LPAREN STAR COMMA STAR RPAREN inputItemList"""
    p[0] = ReadStmtNode(items=p[7])


def p_readStmt_parens_empty(p):
    """readStmt : READ LPAREN STAR COMMA STAR RPAREN"""
    p[0] = ReadStmtNode(items=[])


def p_inputItemList_one(p):
    """inputItemList : inputItem"""
    p[0] = [p[1]]


def p_inputItemList_many(p):
    """inputItemList : inputItemList COMMA inputItem"""
    p[0] = p[1] + [p[3]]


def p_inputItem_scalar(p):
    """inputItem : NAME"""
    p[0] = InputItemNode(name=p[1])


def p_inputItem_array(p):
    """inputItem : NAME LPAREN sectionSubscriptList RPAREN"""
    p[0] = InputItemNode(name=p[1], subscripts=p[3])


# ═══════════════════════════════════════════════════════════════
# SUBROUTINE
# ═══════════════════════════════════════════════════════════════

def p_subroutineSubprogram(p):
    """subroutineSubprogram : SUBROUTINE NAME subroutineParList body endSubroutineStmt
                            | SUBROUTINE NAME subroutineParList endSubroutineStmt"""
    body = p[4] if len(p) == 6 else None
    p[0] = SubroutineNode(name=p[2], params=p[3], body=body)


def p_subroutineParList_parens(p):
    """subroutineParList : LPAREN subroutinePars RPAREN"""
    p[0] = p[2]


def p_subroutineParList_empty_parens(p):
    """subroutineParList : LPAREN RPAREN"""
    p[0] = []


def p_subroutineParList_none(p):
    """subroutineParList :"""
    p[0] = []


def p_subroutinePars_one(p):
    """subroutinePars : NAME"""
    p[0] = [p[1]]


def p_subroutinePars_many(p):
    """subroutinePars : subroutinePars COMMA NAME"""
    p[0] = p[1] + [p[3]]


def p_endSubroutineStmt(p):
    """endSubroutineStmt : END
                         | END SUBROUTINE
                         | END SUBROUTINE NAME"""
    p[0] = None


def p_callStmt_noargs(p):
    """callStmt : CALL NAME"""
    p[0] = CallStmtNode(name=p[2], args=[])


def p_callStmt_args(p):
    """callStmt : CALL NAME LPAREN subroutineArgList RPAREN"""
    p[0] = CallStmtNode(name=p[2], args=p[4])


def p_callStmt_empty_args(p):
    """callStmt : CALL NAME LPAREN RPAREN"""
    p[0] = CallStmtNode(name=p[2], args=[])


def p_subroutineArgList_one(p):
    """subroutineArgList : subroutineArg"""
    p[0] = [p[1]]


def p_subroutineArgList_many(p):
    """subroutineArgList : subroutineArgList COMMA subroutineArg"""
    p[0] = p[1] + [p[3]]


def p_subroutineArg(p):
    """subroutineArg : expression"""
    p[0] = SubroutineArgNode(value=p[1])


# ═══════════════════════════════════════════════════════════════
# FUNCTION 
# ═══════════════════════════════════════════════════════════════

def p_functionSubprogram_typed(p):
    """functionSubprogram : typeSpec FUNCTION NAME functionParList body endFunctionStmt
                          | typeSpec FUNCTION NAME functionParList endFunctionStmt"""
    params = p[4]
    body = p[5] if len(p) == 7 else None
    p[0] = FunctionNode(name=p[3], type_spec=p[1], params=params, result_var=None, body=body)

def p_functionParList_parens(p):
    """functionParList : LPAREN functionPars RPAREN"""
    p[0] = p[2]


def p_functionParList_empty(p):
    """functionParList : LPAREN RPAREN"""
    p[0] = []


def p_functionPars_one(p):
    """functionPars : NAME"""
    p[0] = [p[1]]


def p_functionPars_many(p):
    """functionPars : functionPars COMMA NAME"""
    p[0] = p[1] + [p[3]]


def p_endFunctionStmt(p):
    """endFunctionStmt : END
                       | END FUNCTION
                       | END FUNCTION NAME"""
    p[0] = None


# ═══════════════════════════════════════════════════════════════
# Expressões
# ═══════════════════════════════════════════════════════════════

def p_expression(p):
    """expression : level5Expr"""
    p[0] = p[1]


def p_level5Expr_base(p):
    """level5Expr : equivOperand"""
    p[0] = p[1]


def p_level5Expr_neqv(p):
    """level5Expr : level5Expr NEQV equivOperand"""
    p[0] = BinaryOpNode(op='NEQV', left=p[1], right=p[3])


def p_level5Expr_eqv(p):
    """level5Expr : level5Expr EQV equivOperand"""
    p[0] = BinaryOpNode(op='EQV', left=p[1], right=p[3])


def p_equivOperand_base(p):
    """equivOperand : orOperand"""
    p[0] = p[1]


def p_equivOperand_lor(p):
    """equivOperand : equivOperand LOR orOperand"""
    p[0] = BinaryOpNode(op='LOR', left=p[1], right=p[3])


def p_orOperand_base(p):
    """orOperand : andOperand"""
    p[0] = p[1]


def p_orOperand_land(p):
    """orOperand : orOperand LAND andOperand"""
    p[0] = BinaryOpNode(op='LAND', left=p[1], right=p[3])


def p_andOperand_base(p):
    """andOperand : level4Expr"""
    p[0] = p[1]


def p_andOperand_not(p):
    """andOperand : LNOT level4Expr"""
    p[0] = UnaryOpNode(op='NOT', operand=p[2])


def p_level4Expr_base(p):
    """level4Expr : level3Expr"""
    p[0] = p[1]


def p_level4Expr_relop(p):
    """level4Expr : level4Expr relOp level3Expr"""
    p[0] = BinaryOpNode(op=p[2], left=p[1], right=p[3])


def p_relOp(p):
    """relOp : LT
             | LE
             | EQ
             | NE
             | GT
             | GE"""
    p[0] = p[1]


def p_level3Expr_base(p):
    """level3Expr : level2Expr"""
    p[0] = p[1]


def p_level3Expr_concat(p):
    """level3Expr : level3Expr CONCATOP level2Expr"""
    p[0] = BinaryOpNode(op='CONCATOP', left=p[1], right=p[3])


def p_level2Expr_base(p):
    """level2Expr : addOperand"""
    p[0] = p[1]


def p_level2Expr_signed_plus(p):
    """level2Expr : PLUS addOperand %prec UPLUS"""
    p[0] = UnaryOpNode(op='+', operand=p[2])


def p_level2Expr_signed_minus(p):
    """level2Expr : MINUS addOperand %prec UMINUS"""
    p[0] = UnaryOpNode(op='-', operand=p[2])


def p_level2Expr_add(p):
    """level2Expr : level2Expr PLUS addOperand"""
    p[0] = BinaryOpNode(op='+', left=p[1], right=p[3])


def p_level2Expr_sub(p):
    """level2Expr : level2Expr MINUS addOperand"""
    p[0] = BinaryOpNode(op='-', left=p[1], right=p[3])


def p_addOperand_base(p):
    """addOperand : multOperand"""
    p[0] = p[1]


def p_addOperand_mul(p):
    """addOperand : addOperand STAR multOperand"""
    p[0] = BinaryOpNode(op='*', left=p[1], right=p[3])


def p_addOperand_div(p):
    """addOperand : addOperand DIV multOperand"""
    p[0] = BinaryOpNode(op='/', left=p[1], right=p[3])


def p_multOperand_base(p):
    """multOperand : primary"""
    p[0] = p[1]


def p_multOperand_power(p):
    """multOperand : multOperand POWER primary"""
    p[0] = BinaryOpNode(op='**', left=p[1], right=p[3])


def p_primary_icon(p):
    """primary : ICON"""
    p[0] = IntLiteralNode(value=p[1])


def p_primary_rdcon(p):
    """primary : RDCON"""
    p[0] = RealLiteralNode(value=p[1])


def p_primary_scon(p):
    """primary : SCON"""
    p[0] = StringLiteralNode(value=p[1])


def p_primary_true(p):
    """primary : TRUE"""
    p[0] = LogicalLiteralNode(value=True)


def p_primary_false(p):
    """primary : FALSE"""
    p[0] = LogicalLiteralNode(value=False)


def p_primary_name(p):
    """primary : NAME"""
    p[0] = VariableNode(name=p[1])


def p_primary_array_or_call(p):
    """primary : NAME LPAREN sectionSubscriptList RPAREN"""
    p[0] = ArrayAccessNode(name=p[1], subscripts=p[3])


def p_primary_call_noargs(p):
    """primary : NAME LPAREN RPAREN"""
    p[0] = FuncCallNoArgsNode(name=p[1])


def p_primary_paren(p):
    """primary : LPAREN expression RPAREN"""
    p[0] = p[2]


# ─────────────────────────────────────────────────────────────
# Subscritos de array
# ─────────────────────────────────────────────────────────────

def p_sectionSubscriptList_one(p):
    """sectionSubscriptList : sectionSubscript"""
    p[0] = [p[1]]


def p_sectionSubscriptList_many(p):
    """sectionSubscriptList : sectionSubscriptList COMMA sectionSubscript"""
    p[0] = p[1] + [p[3]]


def p_sectionSubscript_index(p):
    """sectionSubscript : expression"""
    p[0] = SubscriptNode(index=p[1])


def p_sectionSubscript_range_both(p):
    """sectionSubscript : expression COLON expression"""
    p[0] = SubscriptSectionNode(lower=p[1], upper=p[3])


def p_sectionSubscript_range_lower(p):
    """sectionSubscript : expression COLON"""
    p[0] = SubscriptSectionNode(lower=p[1])


def p_sectionSubscript_range_upper(p):
    """sectionSubscript : COLON expression"""
    p[0] = SubscriptSectionNode(upper=p[2])


def p_sectionSubscript_range_all(p):
    """sectionSubscript : COLON"""
    p[0] = SubscriptSectionNode()


def p_sectionSubscript_stride(p):
    """sectionSubscript : expression COLON expression COLON expression"""
    p[0] = SubscriptSectionNode(lower=p[1], upper=p[3], stride=p[5])


# ═══════════════════════════════════════════════════════════════
# Tratamento de erros
# ═══════════════════════════════════════════════════════════════

def p_error(p):
    if p:
        print(f"Erro sintático no token '{p.value}' (tipo={p.type}) na linha {p.lineno}")
    else:
        print("Erro sintático: fim de ficheiro inesperado")


# ═══════════════════════════════════════════════════════════════
# Construção do parser
# ═══════════════════════════════════════════════════════════════

parser = yacc.yacc(debug=False, write_tables=False)


def parse_file(path: str):
    with open(path, "r", encoding="utf-8") as handle:
        source = handle.read()
    lexer.lineno = 1
    return parser.parse(source, lexer=lexer)


def compile_to_vm(ast: ASTNode) -> str:
    context = Context()
    body_code = ast.to_vm(context)
    body_lines = [line for line in body_code.splitlines() if line]
    allocations = ["PUSHI 0"] * context.next_offset
    utils_path = os.path.join(os.path.dirname(__file__), "..", "utils")
    support_functions = load_utilities(utils_path)
    return "\n".join(allocations + ["START"] + body_lines + ["STOP"] + support_functions)


def main(argv=None):
    parser_cli = argparse.ArgumentParser(
        description="Parse um ficheiro Fortran 90 e imprime a AST."
    )
    parser_cli.add_argument("path", help="caminho para o ficheiro Fortran 90")
    args = parser_cli.parse_args(argv)

    ast = parse_file(args.path)
    code = compile_to_vm(ast) if ast else "Parsing falhou"
    print(ast.to_string() if ast else "Parsing falhou")
    print(code)


if __name__ == "__main__":
    main()
