PROGRAM TEST_MIXED_ARITH
  INTEGER I1, I2
  REAL R1, R2
  
  I1 = 10
  I2 = 5
  R1 = 2.5
  R2 = 1.5

  ! --- Inteiros ---
  PRINT *, "INT + INT (10+5): ", I1 + I2
  PRINT *, "INT - INT (10-5): ", I1 - I2
  PRINT *, "INT * INT (10*5): ", I1 * I2
  PRINT *, "INT / INT (10/5): ", I1 / I2

  ! --- Reais ---
  PRINT *, "REAL + REAL (2.5+1.5): ", R1 + R2
  PRINT *, "REAL - REAL (2.5-1.5): ", R1 - R2
  PRINT *, "REAL * REAL (2.5*1.5): ", R1 * R2
  PRINT *, "REAL / REAL (2.5/1.5): ", R1 / R2

  ! --- Misto ---
  PRINT *, "INT + REAL (10+2.5): ", I1 + R1
  PRINT *, "REAL + INT (2.5+10): ", R1 + I1
  PRINT *, "INT * REAL (10*2.5): ", I1 * R1

  ! --- Comparações ---
  PRINT *, "REAL > REAL (2.5 > 1.5): ", R1 > R2
  PRINT *, "REAL < REAL (2.5 < 1.5): ", R1 < R2
  PRINT *, "INT == INT (10 == 10): ", I1 == 10

  ! --- Funções ---
  PRINT *, "ABS(-5): ", ABS(-5)
  PRINT *, "FABS(-5.0): ", FABS(-5.0)
  PRINT *, "SQRT(25.0): ", SQRT(25.0)
  PRINT *, "SIN(0.0): ", SIN(0.0)
  PRINT *, "COS(0.0): ", COS(0.0)
  PRINT *, "POW(2, 3): ", 2 ** 3

END PROGRAM
