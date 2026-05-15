REAL FUNCTION FMIN(A, B)
    REAL A, B
    IF (A .LT. B) THEN
        FMIN = A
    ELSE
        FMIN = B
    ENDIF
    RETURN
END
