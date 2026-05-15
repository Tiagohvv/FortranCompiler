PROGRAM GRADES
  ! Expected (input 85): B
  INTEGER GRADE
  PRINT *, 'Enter grade value = '
  READ *, GRADE
  IF ( GRADE >= 90 ) THEN
    PRINT *, 'A'
  ELSE IF ( GRADE >= 80 ) THEN
    PRINT *, 'B'
  ELSE IF ( GRADE >= 70 ) THEN
    PRINT *, 'C'
  ELSE IF ( GRADE >= 60 ) THEN
    PRINT *, 'D'
  ELSE
    PRINT *, 'F'                
  END IF
END