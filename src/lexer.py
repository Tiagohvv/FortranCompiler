import ply.lex as lex

reserved = {
    'PROGRAM': 'PROGRAM',
    'END': 'END',
    'INTEGER': 'INTEGER',
    'REAL': 'REAL',
    'LOGICAL': 'LOGICAL',
    'PRINT': 'PRINT',
    'READ': 'READ',
    'IF': 'IF',
    'THEN': 'THEN',
    'ELSE': 'ELSE',
    'ENDIF': 'ENDIF',
    'DO': 'DO',
    'CONTINUE': 'CONTINUE',
    'GOTO': 'GOTO'
}

tokens = [
    'ID', 'NUM', 'FLOAT_NUM', 'STRING', 'COMMA', 'ASTERISK', 'EQUALS',
    'PLUS', 'MINUS', 'DIVIDE', 'LPAREN', 'RPAREN', 'DOT',
    'TRUE', 'FALSE', 'LE', 'GE', 'EQ', 'NE', 'LT', 'GT', 'AND', 'OR', 'NOT'
] + list(reserved.values())

t_COMMA = r','
t_ASTERISK = r'\*'
t_EQUALS = r'='
t_PLUS = r'\+'
t_MINUS = r'-'
t_DIVIDE = r'/'
t_LPAREN = r'\('
t_RPAREN = r'\)'
t_DOT = r'\.'

def t_TRUE(t):
    r'\.(?i:TRUE)\.'
    return t

def t_FALSE(t):
    r'\.(?i:FALSE)\.'
    return t

def t_LE(t):
    r'\.(?i:LE)\.'
    return t

def t_GE(t):
    r'\.(?i:GE)\.'
    return t

def t_EQ(t):
    r'\.(?i:EQ)\.'
    return t

def t_NE(t):
    r'\.(?i:NE)\.'
    return t

def t_LT(t):
    r'\.(?i:LT)\.'
    return t

def t_GT(t):
    r'\.(?i:GT)\.'
    return t

def t_AND(t):
    r'\.(?i:AND)\.'
    return t

def t_OR(t):
    r'\.(?i:OR)\.'
    return t

def t_NOT(t):
    r'\.(?i:NOT)\.'
    return t

# Regra para números reais
def t_FLOAT_NUM(t):
    r'(\d+\.\d*|\.\d+)'
    t.value = float(t.value)
    return t

# Regra para números inteiros e Labels das linhas
def t_NUM(t):
    r'\d+'
    t.value = int(t.value)
    return t

# Strings delimitadas
def t_STRING(t):
    r"'[^']*'"
    t.value = t.value[1:-1] # Remove as ' ' do texto
    return t

# Identificadores
def t_ID(t):
    r'[a-zA-Z_][a-zA-Z_0-9]*'
    t.type = reserved.get(t.value.upper(), 'ID') # Se não for keyword, é ID 
    return t

# Ignorar comentários
def t_COMMENT(t):
    r'^(!).*'
    t.lexer.lineno += t.value.count("\n")
    pass

def t_COMMENT_2(t):
    r'^(C).*'
    t.lexer.lineno += t.value.count("\n")
    pass

def t_COMMENT_3(t):
    r'^(\*).*'
    t.lexer.lineno += t.value.count("\n")
    pass
    
# Ignorar espaços e tabs
t_ignore = " \t\r"

def t_newline(t):
    r'\n+'
    t.lexer.lineno += len(t.value)

# Em caso de erro léxico, para e avisa a linha do erro
def t_error(t):
    print(f"Caractere ilegal '{t.value[0]}' na linha {t.lexer.lineno}")
    t.lexer.skip(1)

lexer = lex.lex()
