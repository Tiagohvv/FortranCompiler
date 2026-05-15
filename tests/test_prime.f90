PROGRAM PRIMO
  ! Expected (input 7): 7 e um numero primo
  ! Expected (input 10): 10 nao e um numero primo
  INTEGER NUM, I
  LOGICAL ISPRIM
  PRINT *, 'Introduza um numero inteiro positivo:'
  READ *, NUM
  ISPRIM = .TRUE.
  I = 2
  20 IF (I .LE. (NUM/2) .AND. ISPRIM) THEN
    IF (MOD(NUM, I) .EQ. 0) THEN
      ISPRIM = .FALSE.
    ENDIF
    I = I + 1
    GOTO 20
  ENDIF
  IF (ISPRIM) THEN
    PRINT *, NUM, ' e um numero primo'
  ELSE
    PRINT *, NUM, ' nao e um numero primo'
  ENDIF
END