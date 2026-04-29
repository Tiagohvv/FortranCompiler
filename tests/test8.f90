PROGRAM EXEMPLO_IF
INTEGER X
X = 5
IF (X .GT. 0) THEN
PRINT *, 'X é positivo'
ELSE IF (X .EQ. 0) THEN
PRINT *, 'X é zero'
ELSE
PRINT *, 'X é negativo'
ENDIF
END