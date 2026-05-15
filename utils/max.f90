INTEGER FUNCTION MAX(A, B)
    INTEGER A, B
    IF (A .GT. B) THEN
        MAX = A
    ELSE
        MAX = B
    ENDIF
    RETURN
END
