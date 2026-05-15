REAL FUNCTION FMAX(A, B)
    REAL A, B
    IF (A .GT. B) THEN
        FMAX = A
    ELSE
        FMAX = B
    ENDIF
    RETURN
END
