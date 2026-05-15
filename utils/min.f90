INTEGER FUNCTION MIN(A, B)
    INTEGER A, B
    IF (A .LT. B) THEN
        MIN = A
    ELSE
        MIN = B
    ENDIF
    RETURN
END
