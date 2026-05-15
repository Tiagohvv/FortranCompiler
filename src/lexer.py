import ply.lex as lex

reserved = {
    'PROGRAM': 'PROGRAM',
    'END': 'END',
    'INTEGER': 'INTEGER',
    'REAL': 'REAL',
    'LOGICAL': 'LOGICAL',
    'CHARACTER': 'CHARACTER',
    'PRINT': 'PRINT',
    'READ': 'READ',
    'IF': 'IF',
    'THEN': 'THEN',
    'ELSE': 'ELSE',
    'ENDIF': 'ENDIF',
    'ELSEIF': 'ELSEIF',
    'WHILE': 'WHILE',
    'DO': 'DO',
    'ENDDO': 'ENDDO',
    'CONTINUE': 'CONTINUE',
    'GOTO': 'GOTO',
    'GO': 'GO',
    'TO': 'TO',
    'STOP': 'STOP',
    'RETURN': 'RETURN',
    'SUBROUTINE': 'SUBROUTINE',
    'FUNCTION': 'FUNCTION',
    'RECURSIVE': 'RECURSIVE',
    'CALL': 'CALL',
    'PARAMETER': 'PARAMETER',
}

tokens = [
    'NAME', 'ICON', 'RDCON', 'SCON', 'COMMA', 'STAR', 'ASSIGN',
    'PLUS', 'MINUS', 'DIV', 'LPAREN', 'RPAREN', 'COLON',
    'POWER', 'CONCATOP',
    'TRUE', 'FALSE', 'LE', 'GE', 'EQ', 'NE', 'LT', 'GT',
    'EQV', 'NEQV', 'LAND', 'LOR', 'LNOT',
    'ENDPROGRAM', 'ENDSUBROUTINE', 'ENDFUNCTION',
] + list(reserved.values())

t_COMMA = r','
t_STAR = r'\*'
t_ASSIGN = r'='
t_PLUS = r'\+'
t_MINUS = r'-'
t_DIV = r'/'
t_LPAREN = r'\('
t_RPAREN = r'\)'
t_COLON = r':'
t_POWER = r'\*\*'
t_CONCATOP = r'//'

def t_ELSEIF(t):
    r'(?i:ELSE)[ \t]*(?i:IF)'
    raw = t.value
    t.type = 'ELSEIF'
    t.value = 'ELSEIF'
    t.lexer.lineno += raw.count("\n")
    return t

def t_ENDPROGRAM(t):
    r'(?i:END)[ \t]+(?i:PROGRAM)'
    t.value = 'END PROGRAM'
    return t

def t_ENDSUBROUTINE(t):
    r'(?i:END)[ \t]+(?i:SUBROUTINE)'
    t.value = 'END SUBROUTINE'
    return t

def t_ENDFUNCTION(t):
    r'(?i:END)[ \t]+(?i:FUNCTION)'
    t.value = 'END FUNCTION'
    return t

def t_ENDDO(t):
    r'(?i:END)[ \t]+(?i:DO)'
    t.value = 'END DO'
    return t

def t_ENDIF(t):
    r'(?i:END)[ \t]+(?i:IF)'
    t.value = 'END IF'
    return t

def t_TRUE(t):
    r'\.(?i:TRUE)\.'
    return t

def t_FALSE(t):
    r'\.(?i:FALSE)\.'
    return t

def t_LE(t):
    r'\.(?i:LE)\.|<='
    return t

def t_GE(t):
    r'\.(?i:GE)\.|>='
    return t

def t_EQ(t):
    r'\.(?i:EQ)\.|=='
    return t

def t_NE(t):
    r'\.(?i:NE)\.|/='
    return t

def t_LT(t):
    r'\.(?i:LT)\.|<'
    return t

def t_GT(t):
    r'\.(?i:GT)\.|>'
    return t

def t_AND(t):
    r'\.(?i:AND)\.'
    t.type = 'LAND'
    return t

def t_OR(t):
    r'\.(?i:OR)\.'
    t.type = 'LOR'
    return t

def t_NOT(t):
    r'\.(?i:NOT)\.'
    t.type = 'LNOT'
    return t

def t_EQV(t):
    r'\.(?i:EQV)\.'
    return t

def t_NEQV(t):
    r'\.(?i:NEQV)\.'
    return t


# Regra para números reais
def t_RDCON(t):
    r'(\d+\.\d*|\.\d+|\d+[eE][+-]?\d+|\d+\.\d*[eE][+-]?\d*|\.\d+[eE][+-]?\d+)'
    t.value = float(t.value)
    return t

# Regra para números inteiros e Labels das linhas
def t_ICON(t):
    r'\d+'
    t.value = int(t.value)
    return t

# Strings delimitadas
def t_SCON(t):
    r"('[^']*')|(\"[^\"]*\")"
    t.value = t.value[1:-1] # Remove as aspas do texto
    return t

# Identificadores
def t_ID(t):
    r'[a-zA-Z_][a-zA-Z_0-9]*'
    t.type = reserved.get(t.value.upper(), 'NAME') # Se não for keyword, é NAME
    return t

# Ignorar comentários
def t_COMMENT(t):
    r'!.*'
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
t_ignore = " \t\r&"

def t_newline(t):
    r'\n+'
    t.lexer.lineno += len(t.value)

# Em caso de erro léxico, para e avisa a linha do erro
def t_error(t):
    print(f"Caractere ilegal '{t.value[0]}' na linha {t.lexer.lineno}")
    t.lexer.skip(1)

lexer = lex.lex()
