PROGRAM NEWTON_SQRT
  ! Expected: SQRT OF 25.0 IS 5.0
  REAL X, L1, L2
  X = 25.0
  L1 = 1.0
  L2 = X / L1
  DO WHILE (FABS(L1 - L2) > 1E-6)
    L1 = (L1 + L2) / 2.0
    L2 = X / L1
  END DO
  PRINT *, 'SQRT OF ', X, ' IS ', L1
END PROGRAM