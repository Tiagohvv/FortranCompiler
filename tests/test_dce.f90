PROGRAM test_dce
  ! Expected: ISTO APARECE
  ! (O resto deve ser removido pela otimização de Código Morto)
  IF (.FALSE.) THEN
    PRINT *, 'ISTO NUNCA DEVE APARECER'
  END IF
  IF (.TRUE.) THEN
    PRINT *, 'ISTO APARECE'
  ELSE
    PRINT *, 'ISTO NAO'
  END IF
  STOP
  PRINT *, 'ISTO TAMBEM NAO'
END PROGRAM
