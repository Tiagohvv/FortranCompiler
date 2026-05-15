PROGRAM TESTDO
  ! Expected: A soma e: 12
  INTEGER I, SUM
  SUM = 0
  DO 10 I = 3, 5
    SUM = SUM + I
  10 CONTINUE
  PRINT *, 'A soma e:', SUM
END
