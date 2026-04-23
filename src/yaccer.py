import ply.yacc as yacc
from lexer import tokens

# Precedência dos operadores:
# Essencial para lidar de forma consistente com coisas como "A .AND. B .OR. C" 
# e "X * Y + Z"
precedence = (
    ('left', 'OR'),
    ('left', 'AND'),
    ('left', 'EQ', 'NE', 'GT', 'LT', 'GE', 'LE'),
    ('left', 'PLUS', 'MINUS'),
    ('left', 'ASTERISK', 'DIVIDE'),
    ('right', 'NOT'),
)

def p_program(p):
    '''program : PROGRAM ID statements END'''
    p[0] = f"// Início do Programa {p[2]}\nSTART\n{p[3]}STOP\n"

def p_statements_multiple(p):
    '''statements : statement statements'''
    p[0] = p[1] + p[2]

def p_statements_single(p):
    '''statements : statement'''
    p[0] = p[1]

# 1. Tratamento do Problema das Labels
# Captura especificamente um NUM no início da instrução
def p_statement(p):
    '''statement : NUM basic_statement
                 | basic_statement'''
    if len(p) == 3:
        p[0] = f"LABEL {p[1]}:\n" + p[2]
    else:
        p[0] = p[1]

# Divide os diferentes tipos de instruções Fortran suportadas
def p_basic_statement(p):
    '''basic_statement : print_stmt
                       | read_stmt
                       | declaration
                       | assignment
                       | continue_stmt
                       | goto_stmt
                       | if_stmt
                       | do_stmt'''
    p[0] = p[1]

def p_declaration(p):
    '''declaration : type id_list'''
    p[0] = f"// Declarou variáveis do tipo {p[1]}\n"

def p_type(p):
    '''type : INTEGER
            | REAL
            | LOGICAL'''
    p[0] = p[1]

def p_id_list_multiple(p):
    '''id_list : lvalue COMMA id_list'''
    pass

def p_id_list_single(p):
    '''id_list : lvalue'''
    pass

# Variáveis (lvalue) com ou sem Array
def p_lvalue_id(p):
    '''lvalue : ID'''
    p[0] = p[1]

# Adição de parênteses à lista para indexação (Exemplo 4)
def p_lvalue_array(p):
    '''lvalue : ID LPAREN expr RPAREN'''
    # Se num print pusermos NUMS(I), ele vai reconhecer como "NUMS[PUSHG I]".
    # Limpamos as novas linhas de p[3] só por estilo aqui.
    p[0] = f"{p[1]}[{p[3].strip()}]" 

def p_print_stmt(p):
    '''print_stmt : PRINT ASTERISK COMMA print_items'''
    p[0] = p[4]

def p_print_items_multiple(p):
    '''print_items : expr COMMA print_items'''
    p[0] = p[1] + "WRITE\n" + p[3]

def p_print_items_single(p):
    '''print_items : expr'''
    p[0] = p[1] + "WRITE\n"

def p_read_stmt(p):
    '''read_stmt : READ ASTERISK COMMA lvalue'''
    p[0] = "READ\nSTOREG " + p[4] + "\n"

def p_assignment(p):
    '''assignment : lvalue EQUALS expr'''
    p[0] = p[3] + f"STOREG {p[1]}\n"

def p_continue_stmt(p):
    '''continue_stmt : CONTINUE'''
    p[0] = "// CONTINUE (não faz nada internamente além de existir)\n"

def p_goto_stmt(p):
    '''goto_stmt : GOTO NUM'''
    p[0] = f"JUMP {p[2]}\n"

def p_if_stmt(p):
    '''if_stmt : IF LPAREN expr RPAREN THEN statements ENDIF
               | IF LPAREN expr RPAREN THEN statements ELSE statements ENDIF'''
    if len(p) == 8:
        p[0] = f"// IF COND\n" + p[3] + "JZ LABEL_ENDIF\n" + p[6] + "LABEL_ENDIF:\n"
    else:
        p[0] = f"// IF-ELSE COND\n" + p[3] + "JZ LABEL_ELSE\n" + p[6] + "JUMP LABEL_ENDIF\nLABEL_ELSE:\n" + p[8] + "LABEL_ENDIF:\n"

def p_do_stmt(p):
    '''do_stmt : DO NUM ID EQUALS expr COMMA expr'''
    p[0] = f"// Setup Loop DO (Iterador: {p[3]} delimitador p/ Loop {p[2]})\n"

# 3. Operadores Aritméticos (.AND., .OR., *, /, etc)
def p_expr_binop(p):
    '''expr : expr PLUS expr
            | expr MINUS expr
            | expr ASTERISK expr
            | expr DIVIDE expr
            | expr AND expr
            | expr OR expr
            | expr GE expr
            | expr LE expr
            | expr EQ expr
            | expr NE expr
            | expr GT expr
            | expr LT expr'''
            
    p[0] = p[1] + p[3] + f"OP_{p[2]}\n"  

def p_expr_not(p):
    '''expr : NOT expr'''
    p[0] = p[2] + "NOT\n"

def p_expr_group(p):
    '''expr : LPAREN expr RPAREN'''
    p[0] = p[2]

def p_expr_string(p):
    '''expr : STRING'''
    p[0] = f'PUSHS "{p[1]}"\n'

def p_expr_num(p):
    '''expr : NUM'''
    p[0] = f'PUSHI {p[1]}\n'

def p_expr_float(p):
    '''expr : FLOAT_NUM'''
    p[0] = f'PUSHF {p[1]}\n'

def p_expr_lvalue(p):
    '''expr : lvalue'''
    p[0] = f'PUSHG {p[1]}\n'

def p_expr_bool(p):
    '''expr : TRUE
            | FALSE'''
    val = 1 if p[1].upper() == '.TRUE.' else 0
    p[0] = f'PUSHI {val}\n'

def p_error(p):
    if p:
        print(f"Erro de sintaxe próximo ao token '{p.value}' (linha {p.lineno})")
    else:
        print("Erro de sintaxe no final do ficheiro (EOF).")

# Inicializa o parser
parser = yacc.yacc()

if __name__ == '__main__':
    # Teste abrangente de tudo o que atualizámos
    codigo_fortran = '''PROGRAM TESTE
INTEGER NUMS(5)
X = 5 * 2
10 CONTINUE
IF (X .GT. 3 .AND. .TRUE.) THEN
PRINT *, 'X E MAIOR!'
ENDIF
GOTO 10
END'''

    print("----- Código Fortran Original -----")
    print(codigo_fortran)
    print("\n----- A compilar com ply.yacc... -----")
    result = parser.parse(codigo_fortran)
    
    print("\n----- Código de Máquina (VM) Gerado -----")
    print(result)
