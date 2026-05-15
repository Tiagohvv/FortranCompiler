PROGRAM TESTARRAY
  ! Expected (if size >= 5): NUMS(1): 12, NUMS(2): 20, NUMS(5): 50, NUMS(1): 12
  PRINT *, 'enter the size of the array:'
  INTEGER SIZE
  READ *, SIZE
  INTEGER NUMS(SIZE)
  INTEGER I
  I = 2
  NUMS(1) = 12
  NUMS(I) = 20
  PRINT *, 'NUMS(1):', NUMS(1)
  PRINT *, 'NUMS(2):', NUMS(2)
  NUMS(3) = 30
  NUMS(4) = 40
  NUMS(5) = NUMS(4) + 10
  PRINT *, 'NUMS(5):', NUMS(5)
  PRINT *, 'NUMS(1):', NUMS(1)
END
