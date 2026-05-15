PROGRAM TESTARITH
  ! Expected: 20, 30, 0, -5, 100
  INTEGER A, B, C, RES
  A = 10
  B = 5
  C = 2
  RES = A + B * C
  PRINT *, RES
  RES = (A + B) * C
  PRINT *, RES
  RES = A / B - C
  PRINT *, RES
  RES = -A + (+B)
  PRINT *, RES
  RES = A ** C
  PRINT *, RES
END
